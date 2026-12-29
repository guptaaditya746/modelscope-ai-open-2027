"""Replay one group of AgentX traces against a real SGLang server and save its cached-token counts.

The script starts the server itself (child process), replays every request one at a time in the
fixed global order, reads meta_info.cached_tokens, then stops the server. One run = one cache size.

  python scripts/agentx_server.py --traces FILE --plan results/agentx_plan.json --group dev \
      --size 0 --repeat 0 --out RUN_DIR --model MODEL_DIR [--limit 50]
"""
import argparse
import http.client
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from agentx import load, schedule, tokens  # noqa: E402


def post(conn, path, body):
    conn.request("POST", path, json.dumps(body), {"Content-Type": "application/json"})
    resp = conn.getresponse()
    data = resp.read()
    if resp.status != 200:
        raise RuntimeError(f"HTTP {resp.status}: {data[:300]!r}")
    return json.loads(data)


def get(conn, path):
    conn.request("GET", path)
    resp = conn.getresponse()
    return resp.status, resp.read()


def gpu_mib(root_pid):
    """GPU memory (MiB) used by the server process tree, from nvidia-smi."""
    kids, parent = {root_pid}, {}
    for d in Path("/proc").iterdir():
        if d.name.isdigit():
            try:
                parent[int(d.name)] = int((d / "stat").read_text().rsplit(")", 1)[1].split()[1])
            except (OSError, IndexError, ValueError):
                pass
    changed = True
    while changed:
        changed = False
        for pid, ppid in parent.items():
            if ppid in kids and pid not in kids:
                kids.add(pid)
                changed = True
    out = subprocess.run(["nvidia-smi", "--query-compute-apps=pid,used_memory", "--format=csv,noheader,nounits"],
                         capture_output=True, text=True, timeout=60).stdout
    return sum(int(m) for pid, m in (line.split(",") for line in out.strip().splitlines()) if int(pid) in kids)


def gpu_name():
    out = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"],
                         capture_output=True, text=True, timeout=60).stdout.strip()
    return out


def wait_ready(port, proc, timeout):
    start = time.time()
    while time.time() - start < timeout:
        if proc.poll() is not None:
            raise RuntimeError("server exited during start-up")
        try:
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
            status, _ = get(conn, "/health_generate")
            if status == 200:
                return conn
        except OSError:
            pass
        time.sleep(3)
    raise TimeoutError("server not ready")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--traces", required=True)
    ap.add_argument("--plan", required=True)
    ap.add_argument("--group", choices=("dev", "heldout"), required=True)
    ap.add_argument("--size", type=int, required=True, help="index into plan sizes")
    ap.add_argument("--repeat", type=int, required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--port", type=int, default=31907)
    ap.add_argument("--limit", type=int, default=0, help="smoke test: only the first N requests")
    ap.add_argument("--chunk", type=int, default=0, help="override the plan's chunked-prefill size")
    args = ap.parse_args()

    plan = json.loads(Path(args.plan).read_text())
    capacity = plan["sizes_tokens"][args.size]
    ids = set(plan["groups"][args.group])
    rows = schedule([t for t in load(Path(args.traces)) if t["id"] in ids])
    if args.limit:
        rows = rows[: args.limit]
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    tag = f"{args.group}_s{args.size}_r{args.repeat}" + (f"_smoke{args.limit}" if args.limit else "") \
        + (f"_chunk{args.chunk}" if args.chunk else "")
    log = open(out / f"{tag}.server.log", "w")
    cmd = [sys.executable, "-m", "sglang.launch_server", "--model-path", args.model,
           "--port", str(args.port), "--host", "127.0.0.1",
           "--max-total-tokens", str(capacity), "--mem-fraction-static", str(plan["mem_fraction_static"]),
           "--radix-eviction-policy", "lru", "--page-size", "1",
           "--chunked-prefill-size", str(args.chunk or plan["chunked_prefill_size"]),
           "--context-length", str(plan["context_length"]),
           "--max-running-requests", "4", "--disable-decode-cuda-graph", "--disable-prefill-cuda-graph",
           "--skip-tokenizer-init", "--attention-backend", "triton", "--sampling-backend", "pytorch", "--random-seed", str(args.repeat), "--log-level", "warning"]
    t0 = time.time()
    env = dict(os.environ, MAX_JOBS="2")
    # JIT kernels need ninja and nvcc: both come with the pip wheels inside this venv.
    venv_bin = str(Path(sys.executable).parent)
    cuda = Path(venv_bin).parent / "lib/python3.11/site-packages/nvidia/cu13"
    env["PATH"] = os.pathsep.join([venv_bin, str(cuda / "bin"), env.get("PATH", "")])
    env.setdefault("CUDA_HOME", str(cuda))
    proc = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, env=env)
    try:
        conn = wait_ready(args.port, proc, 900)
        startup = time.time() - t0
        info = json.loads(get(conn, "/get_server_info")[1])
        real_cap = info.get("max_total_num_tokens") or info.get("internal_states", [{}])[0].get("max_total_num_tokens")
        cached, prompt = [], []
        t1 = time.time()
        for i, r in enumerate(rows):
            ids_ = tokens(r["num"], r["blocks"])
            res = post(conn, "/generate", {"input_ids": ids_, "sampling_params":
                                           {"max_new_tokens": 1, "temperature": 0.0, "ignore_eos": True}})
            meta = res["meta_info"]
            if meta["prompt_tokens"] != len(ids_):
                raise RuntimeError("server prompt length differs from the sent prompt")
            cached.append(meta["cached_tokens"])
            prompt.append(len(ids_))
            if i % 500 == 0:
                print(f"{tag} {i}/{len(rows)} hit so far {sum(cached)/sum(prompt):.4f}", flush=True)
        replay_s = time.time() - t1
        mib = gpu_mib(proc.pid)
        result = dict(group=args.group, size_index=args.size, capacity_requested=capacity,
                      server_max_total_tokens=real_cap, repeat=args.repeat, requests=len(rows),
                      cached=cached, prompt=prompt, startup_s=round(startup, 1), replay_s=round(replay_s, 1),
                      hit_rate=sum(cached) / sum(prompt),
                      chunked_prefill_size=args.chunk or plan["chunked_prefill_size"], server_info_version=info.get("version"),
                      server_gpu_mib=mib, gpu=gpu_name())
        (out / f"{tag}.json").write_text(json.dumps(result))
        print(f"{tag} done: hit {result['hit_rate']:.4f} requests {len(rows)} replay {replay_s:.0f}s "
              f"pool {real_cap} gpu {mib} MiB", flush=True)
    finally:
        proc.send_signal(signal.SIGTERM)
        try:
            proc.wait(60)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(30)
        log.close()


if __name__ == "__main__":
    os.environ.setdefault("OMP_NUM_THREADS", "2")
    main()
