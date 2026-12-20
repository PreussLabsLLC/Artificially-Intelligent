python - <<'PY'
import torch
import platform

print("Architecture:", platform.machine())
print("PyTorch:", torch.__version__)
print("MPS built:", torch.backends.mps.is_built())
print("MPS available:", torch.backends.mps.is_available())

if torch.backends.mps.is_available():
    x = torch.rand(1024, 1024, device="mps")
    print("GPU test:", x.mean().item())
    print("Recommended memory:",
          torch.mps.recommended_max_memory() / 2**30, "GiB")
PY
