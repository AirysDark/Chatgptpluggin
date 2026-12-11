# Local model directory

Place local model files in this directory on the server. The admin panel's **AI module → Local** option scans this folder and lists files ending in `.gguf`, `.bin`, `.model`, or `.safetensors`.

Local inference currently supports **GGUF** files only, using `llama-cpp-python`. Install the optional dependency from `server/requirements-local.txt` in the server's virtual environment. Select the `.gguf` filename in the admin panel and save. The model file itself is not stored in Git; upload/copy it to this directory on the deployed host.

For constrained hosts such as PythonAnywhere, confirm available RAM, CPU time, and whether the native runtime can be installed before relying on local inference.