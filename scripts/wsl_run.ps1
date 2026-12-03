# AudiovisualLab — reproducible invocation of the WSL analysis venvs from Windows.
#
# Usage:
#   .\wsl_run.ps1 vision <args...>
#   .\wsl_run.ps1 audio  <args...>   (GPU CUDA libs auto-injected via LD_LIBRARY_PATH,
#                                      reused from the existing pytorch venv -- nothing
#                                      duplicated)
#   .\wsl_run.ps1 ocr    <args...>
#   .\wsl_run.ps1 pytorch <args...>  (the pre-existing env -- read-only reuse)
#
# Example:
#   .\wsl_run.ps1 vision /mnt/c/Users/creynoso/AudiovisualLab/scripts/vision_smoketest.py `
#       --video /mnt/c/Users/creynoso/AudiovisualLab/references/60838340.mp4 `
#       --frames-dir /mnt/c/Users/creynoso/AudiovisualLab/references/frames `
#       --report /mnt/c/Users/creynoso/AudiovisualLab/reports/out.json
#
# Notes:
# - All paths passed in <args...> must already be WSL-style (/mnt/c/...), since
#   they are forwarded verbatim into the WSL process.
# - This script sets MSYS_NO_PATHCONV / MSYS2_ARG_CONV_EXCL equivalents are not
#   needed from PowerShell (that quirk is specific to Git Bash); wsl.exe from
#   PowerShell passes arguments through untouched.

param(
    [Parameter(Mandatory = $true)][ValidateSet("vision", "audio", "ocr", "pytorch")]
    [string]$Env,
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$Args
)

$venvs = @{
    vision  = "/home/lizfer/venvs/vision/bin/python"
    audio   = "/home/lizfer/venvs/audio/bin/python"
    ocr     = "/home/lizfer/venvs/ocr/bin/python"
    pytorch = "/home/lizfer/venvs/pytorch/bin/python"
}

$python = $venvs[$Env]

function Quote-ForBash([string]$s) {
    return "'" + ($s -replace "'", "'\''") + "'"
}

$quotedArgs = ($Args | ForEach-Object { Quote-ForBash $_ }) -join " "

if ($Env -eq "audio") {
    # faster-whisper/ctranslate2 needs libcublas/libcudnn at runtime but does not
    # bundle them itself. Reuse (do not duplicate) the CUDA wheels already
    # installed in the pytorch venv by pointing LD_LIBRARY_PATH at them.
    $pt = "/home/lizfer/venvs/pytorch/lib/python3.12/site-packages/nvidia"
    $ldp = "$pt/cublas/lib:$pt/cudnn/lib:$pt/cuda_runtime/lib:$pt/cufft/lib:$pt/curand/lib:$pt/cusolver/lib:$pt/cusparse/lib:$pt/nvjitlink/lib:$pt/nccl/lib"
    $cmd = "export LD_LIBRARY_PATH=`"$ldp`"; $python $quotedArgs"
} else {
    $cmd = "$python $quotedArgs"
}

wsl.exe -- bash -lc "$cmd"
