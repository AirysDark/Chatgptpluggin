# Local model configuration

**Do not load GGUF models in this Chatgptpluggin server.** The AI module option **AI-Server (uses its saved model settings)** forwards chat to the existing AI-Server at `https://ai-server.ddns.net`.

To use local inference, configure the local model and provider in AI-Server's own settings. Chatgptpluggin then forwards each message to `POST /api/pupii/chat` and preserves the returned AI-Server conversation ID between requests.

The legacy local-model loader remains only for compatibility with older deployments; the current AI-Server module does not invoke it. No GGUF model file needs to be uploaded to this directory, and `llama-cpp-python` is not required for this setup.
