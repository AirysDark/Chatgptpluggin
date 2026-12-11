package com.airysdark.pupii;

import android.content.Context;
import java.io.File;

/** Small, explicit catalog of downloadable GGUF models that run on-device. */
final class OfflineModelCatalog {
    static final class Model {
        final String id, name, repo, filename, size;
        Model(String id, String name, String repo, String filename, String size) {
            this.id = id; this.name = name; this.repo = repo; this.filename = filename; this.size = size;
        }
        String url() { return "https://huggingface.co/" + repo + "/resolve/main/" + filename; }
    }

    static final Model[] MODELS = {
        new Model("qwen05", "Qwen2.5 0.5B Instruct · Q4_K_M · ~0.5 GB",
                "bartowski/Qwen2.5-0.5B-Instruct-GGUF", "Qwen2.5-0.5B-Instruct-Q4_K_M.gguf", "~0.5 GB"),
        new Model("qwen15", "Qwen2.5 1.5B Instruct · Q4_K_M · ~1.1 GB",
                "bartowski/Qwen2.5-1.5B-Instruct-GGUF", "Qwen2.5-1.5B-Instruct-Q4_K_M.gguf", "~1.1 GB"),
        new Model("qwen3", "Qwen2.5 3B Instruct · Q4_K_M · ~2.0 GB",
                "bartowski/Qwen2.5-3B-Instruct-GGUF", "Qwen2.5-3B-Instruct-Q4_K_M.gguf", "~2.0 GB")
    };

    static Model byId(String id) {
        for (Model model : MODELS) if (model.id.equals(id)) return model;
        throw new IllegalArgumentException("Choose a supported offline model.");
    }

    static File directory(Context context) {
        File dir = new File(context.getFilesDir(), "offline-models");
        if (!dir.exists() && !dir.mkdirs()) throw new IllegalStateException("Could not create model storage.");
        return dir;
    }

    static File file(Context context, String id) {
        Model model = byId(id);
        return new File(directory(context), model.filename);
    }

    private OfflineModelCatalog() {}
}
