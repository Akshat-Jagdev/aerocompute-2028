
import json, sys, numpy, scipy, torch
out = {"torch": torch.__version__, "torch_cuda_build": torch.version.cuda, "numpy": numpy.__version__, "scipy": scipy.__version__,
       "torch_threads": torch.get_num_threads(), "cuda_available": torch.cuda.is_available(), "cuda_works": False, "float64_works": None, "error": None}
try:
    assert out["cuda_available"], "torch.cuda.is_available() is False"
    assert torch.cuda.device_count() == 1, "expected exactly one visible GPU"
    p = torch.cuda.get_device_properties(0)
    out.update(gpu=p.name, gpu_memory_bytes=p.total_memory, compute_capability=f"{p.major}.{p.minor}", built_for=torch.cuda.get_arch_list(),
               cudnn=torch.backends.cudnn.version())
    def work(device, dtype):   # the operations the solvers use: slices, products, reductions
        a = torch.arange(64 * 64, dtype=dtype, device=device).reshape(64, 64) / 4096
        a[1:-1, 1:-1] += 0.25 * (a[:-2, 1:-1] + a[2:, 1:-1] - 2 * a[1:-1, 1:-1])
        return (a @ a * a).sum()
    y = work("cuda", torch.float32)
    torch.cuda.synchronize()
    assert y.device == torch.device("cuda:0"), y.device
    assert abs(float(y) / float(work("cpu", torch.float32)) - 1) < 1e-4, "CUDA and CPU disagree"
    out["cuda_works"] = True
    try:
        out["float64_works"] = abs(float(work("cuda", torch.float64)) / float(work("cpu", torch.float64)) - 1) < 1e-12
    except RuntimeError as e:
        out.update(float64_works=False, float64_error=str(e)[:500])
except Exception as e:
    out["error"] = f"{type(e).__name__}: {e}"[:1000]
json.dump(out, open(sys.argv[1], "w"), indent=1)
print(json.dumps(out, indent=1))
