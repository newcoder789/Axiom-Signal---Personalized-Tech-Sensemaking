import os
import sys
import time
import json
import statistics
import subprocess
import psutil
import numpy as np

# Remove expired or invalid HF tokens from environment so public downloads work cleanly
os.environ.pop("HF_TOKEN", None)
os.environ.pop("HUGGINGFACEHUB_API_TOKEN", None)

def get_current_rss_mb():
    process = psutil.Process(os.getpid())
    # memory_info().rss returns bytes on Windows/Linux; convert to MB (1024*1024)
    return process.memory_info().rss / (1024 * 1024)

# 10 test sentence pairs (5 paraphrase pairs, 5 unrelated pairs)
PAIRS = [
    # 5 Paraphrases sharing few or no keywords
    ("The feline rested comfortably on the rug.", "A pet cat was lounging across the carpet.", "paraphrase"),
    ("Automobile speed limits enhance roadway safety.", "Restricting how fast motorists travel reduces traffic accidents.", "paraphrase"),
    ("The corporate leader resigned after severe fiscal losses.", "Due to catastrophic financial debt, the chief executive stepped down.", "paraphrase"),
    ("High temperatures triggered widespread drought conditions across the continent.", "Scorching heat caused acute water shortages in multiple regions.", "paraphrase"),
    ("Physicians advise regular exercise to preserve cardiovascular wellness.", "Doctors recommend daily physical activity to keep one's heart healthy.", "paraphrase"),
    # 5 Unrelated pairs
    ("Quantum computing leverages superposition and entanglement.", "The chef prepared a delicate strawberry soufflé for dessert.", "unrelated"),
    ("Modern compilers optimize abstract syntax trees for performance.", "The soccer tournament concluded with a sudden penalty shootout.", "unrelated"),
    ("PostgreSQL supports robust multi-version concurrency control.", "Tropical cyclones frequently develop over warm ocean currents.", "unrelated"),
    ("Ancient architects erected monolithic limestone pyramids.", "Deep convolutional neural networks process image feature hierarchies.", "unrelated"),
    ("Macroeconomic inflation eroded household consumer purchasing power.", "Cellular mitosis involves precise chromatic separation phases.", "unrelated"),
]

SINGLE_TEXT = "Axiom evaluates emerging tech stacks against personalized developer constraints."
BATCH_32 = [f"Technical evaluation topic {i}: assessing latency, throughput, and developer friction in cloud services." for i in range(32)]

def run_sentence_transformers():
    rss_before = get_current_rss_mb()
    t0 = time.perf_counter()
    from sentence_transformers import SentenceTransformer
    model = SentenceTransformer("all-MiniLM-L6-v2")
    load_time = time.perf_counter() - t0
    rss_loaded = get_current_rss_mb()

    # Dim check
    sample_emb = model.encode("test", convert_to_numpy=True)
    dim = sample_emb.shape[-1]

    # Warmup 5 runs
    for _ in range(5):
        _ = model.encode(SINGLE_TEXT, convert_to_numpy=True)

    # 50 runs for single text
    latencies = []
    for _ in range(50):
        t_start = time.perf_counter()
        _ = model.encode(SINGLE_TEXT, convert_to_numpy=True)
        latencies.append((time.perf_counter() - t_start) * 1000)
    median_single_ms = statistics.median(latencies)

    # Batch of 32
    t_start = time.perf_counter()
    _ = model.encode(BATCH_32, convert_to_numpy=True, batch_size=32)
    batch_32_ms = (time.perf_counter() - t_start) * 1000

    peak_rss = get_current_rss_mb()

    # Paraphrase / similarity check
    similarities = []
    for s1, s2, label in PAIRS:
        e1 = model.encode(s1, convert_to_numpy=True)
        e2 = model.encode(s2, convert_to_numpy=True)
        cos_sim = float(np.dot(e1, e2) / (np.linalg.norm(e1) * np.linalg.norm(e2)))
        similarities.append({"pair": [s1, s2], "label": label, "cosine_sim": round(cos_sim, 4)})

    return {
        "config": "sentence-transformers (all-MiniLM-L6-v2)",
        "dim": int(dim),
        "load_time_sec": round(load_time, 4),
        "rss_before_mb": round(rss_before, 2),
        "rss_loaded_mb": round(rss_loaded, 2),
        "peak_rss_mb": round(peak_rss, 2),
        "rss_increase_mb": round(peak_rss - rss_before, 2),
        "median_single_ms": round(median_single_ms, 2),
        "batch_32_ms": round(batch_32_ms, 2),
        "similarities": similarities
    }

def run_fastembed():
    rss_before = get_current_rss_mb()
    t0 = time.perf_counter()
    from fastembed import TextEmbedding
    model = TextEmbedding(model_name="BAAI/bge-small-en-v1.5")
    load_time = time.perf_counter() - t0
    rss_loaded = get_current_rss_mb()

    # Dim check
    sample_emb = list(model.embed(["test"]))[0]
    dim = len(sample_emb)

    # Warmup 5 runs
    for _ in range(5):
        _ = list(model.embed([SINGLE_TEXT]))

    # 50 runs for single text
    latencies = []
    for _ in range(50):
        t_start = time.perf_counter()
        _ = list(model.embed([SINGLE_TEXT]))
        latencies.append((time.perf_counter() - t_start) * 1000)
    median_single_ms = statistics.median(latencies)

    # Batch of 32
    t_start = time.perf_counter()
    _ = list(model.embed(BATCH_32, batch_size=32))
    batch_32_ms = (time.perf_counter() - t_start) * 1000

    peak_rss = get_current_rss_mb()

    # Paraphrase / similarity check
    similarities = []
    for s1, s2, label in PAIRS:
        e1 = list(model.embed([s1]))[0]
        e2 = list(model.embed([s2]))[0]
        cos_sim = float(np.dot(e1, e2) / (np.linalg.norm(e1) * np.linalg.norm(e2)))
        similarities.append({"pair": [s1, s2], "label": label, "cosine_sim": round(cos_sim, 4)})

    return {
        "config": "fastembed (BAAI/bge-small-en-v1.5)",
        "dim": int(dim),
        "load_time_sec": round(load_time, 4),
        "rss_before_mb": round(rss_before, 2),
        "rss_loaded_mb": round(rss_loaded, 2),
        "peak_rss_mb": round(peak_rss, 2),
        "rss_increase_mb": round(peak_rss - rss_before, 2),
        "median_single_ms": round(median_single_ms, 2),
        "batch_32_ms": round(batch_32_ms, 2),
        "similarities": similarities
    }

def run_app_idle():
    rss_before = get_current_rss_mb()
    # Import FastAPI app from backend
    repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    backend_dir = os.path.join(repo_root, "backend")
    if backend_dir not in sys.path:
        sys.path.insert(0, backend_dir)
    
    from dotenv import load_dotenv
    load_dotenv(os.path.join(backend_dir, ".env"))
    
    # Disable network services like redis/postgres if not running
    os.environ["REDIS_URL"] = ""
    t0 = time.perf_counter()
    import app as fastapi_app
    load_time = time.perf_counter() - t0
    peak_rss = get_current_rss_mb()

    return {
        "config": "FastAPI backend app (idle)",
        "load_time_sec": round(load_time, 4),
        "rss_before_mb": round(rss_before, 2),
        "peak_rss_mb": round(peak_rss, 2),
        "rss_increase_mb": round(peak_rss - rss_before, 2),
    }

if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "all"
    if mode == "st":
        res = run_sentence_transformers()
        print("JSON_START" + json.dumps(res) + "JSON_END")
    elif mode == "fe":
        res = run_fastembed()
        print("JSON_START" + json.dumps(res) + "JSON_END")
    elif mode == "app_idle":
        res = run_app_idle()
        print("JSON_START" + json.dumps(res) + "JSON_END")
    elif mode == "all":
        script_path = os.path.abspath(__file__)
        results = {}
        for sub_mode in ["st", "fe", "app_idle"]:
            print(f"--- Running {sub_mode} in isolated process ---")
            proc = subprocess.run([sys.executable, script_path, sub_mode], capture_output=True, text=True)
            output = proc.stdout
            if "JSON_START" in output and "JSON_END" in output:
                payload = output.split("JSON_START")[1].split("JSON_END")[0]
                results[sub_mode] = json.loads(payload)
            else:
                print(f"Error in {sub_mode}:\nSTDOUT: {proc.stdout}\nSTDERR: {proc.stderr}")
                results[sub_mode] = {"error": proc.stderr}

        # Calculate hosting arithmetic
        st_peak = results.get("st", {}).get("peak_rss_mb", 0)
        fe_peak = results.get("fe", {}).get("peak_rss_mb", 0)
        app_idle = results.get("app_idle", {}).get("peak_rss_mb", 0)
        headroom = 100.0

        results["hosting_estimate_512mb"] = {
            "app_idle_rss_mb": app_idle,
            "st_peak_rss_mb": st_peak,
            "fe_peak_rss_mb": fe_peak,
            "headroom_mb": headroom,
            "st_total_mb": round(app_idle + st_peak + headroom, 2),
            "st_fits_512mb": (app_idle + st_peak + headroom) <= 512.0,
            "fe_total_mb": round(app_idle + fe_peak + headroom, 2),
            "fe_fits_512mb": (app_idle + fe_peak + headroom) <= 512.0,
        }

        out_path = os.path.join(os.path.dirname(script_path), "results.json")
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(results, f, indent=2)
        print(f"Wrote all results to {out_path}")
        print(json.dumps(results, indent=2))
