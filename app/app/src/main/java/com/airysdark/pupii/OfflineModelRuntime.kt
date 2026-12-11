package com.airysdark.pupii

import io.aatricks.llmedge.text.runtime.SmolLM
import kotlinx.coroutines.runBlocking

/**
 * Owns one native llama.cpp model instance. The selected GGUF is loaded locally;
 * this class has no network client and never calls the Pupii server.
 */
class OfflineModelRuntime {
    private var engine: SmolLM? = null
    private var loadedPath: String? = null

    @Synchronized
    fun reply(modelPath: String, prompt: String): String {
        if (engine == null || loadedPath != modelPath) {
            engine?.close()
            engine = null
            val next = SmolLM()
            runBlocking { next.load(modelPath, SmolLM.InferenceParams(contextSize = 2048L, numThreads = 4, generationThreads = 2, nGpuLayers = 0, storeChats = false)) }
            engine = next
            loadedPath = modelPath
        }
        val answer = engine!!.getResponse(prompt).trim()
        if (answer.isEmpty()) return "The offline model returned an empty response."
        return answer
    }

    @Synchronized
    fun close() {
        engine?.close()
        engine = null
        loadedPath = null
    }
}
