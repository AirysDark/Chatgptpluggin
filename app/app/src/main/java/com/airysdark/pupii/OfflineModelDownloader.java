package com.airysdark.pupii;

import android.content.Context;
import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;

/** Downloads selected public GGUF files directly to app-private storage. */
final class OfflineModelDownloader {
    interface ProgressListener { void onProgress(long downloaded, long total); }

    static File download(Context context, String modelId, ProgressListener listener) throws Exception {
        OfflineModelCatalog.Model model = OfflineModelCatalog.byId(modelId);
        File target = OfflineModelCatalog.file(context, modelId);
        if (target.isFile() && target.length() > 1024 * 1024) return target;
        File partial = new File(target.getParentFile(), target.getName() + ".part");
        HttpURLConnection connection = (HttpURLConnection) new URL(model.url()).openConnection();
        connection.setConnectTimeout(20000);
        connection.setReadTimeout(60000);
        connection.setInstanceFollowRedirects(true);
        connection.setRequestProperty("User-Agent", "PupiiChat-Android");
        try {
            int code = connection.getResponseCode();
            if (code < 200 || code >= 300) throw new IllegalStateException("Model download returned HTTP " + code + ".");
            long total = connection.getContentLengthLong();
            long downloaded = 0;
            long lastReported = 0;
            byte[] buffer = new byte[256 * 1024];
            try (InputStream input = connection.getInputStream();
                 FileOutputStream output = new FileOutputStream(partial)) {
                int read;
                while ((read = input.read(buffer)) != -1) {
                    output.write(buffer, 0, read);
                    downloaded += read;
                    if (listener != null && (downloaded - lastReported >= 4L * 1024 * 1024 || (total > 0 && downloaded >= total))) {
                        listener.onProgress(downloaded, total);
                        lastReported = downloaded;
                    }
                }
                output.getFD().sync();
            }
            if (downloaded < 1024 * 1024) throw new IllegalStateException("Downloaded file is too small to be a valid GGUF model.");
            if (target.exists() && !target.delete()) throw new IllegalStateException("Could not replace old model file.");
            if (!partial.renameTo(target)) throw new IllegalStateException("Could not finalize downloaded model.");
            return target;
        } catch (Exception error) {
            // Keep partial downloads out of the visible model list; a later retry starts cleanly.
            if (partial.exists()) partial.delete();
            throw error;
        } finally {
            connection.disconnect();
        }
    }

    private OfflineModelDownloader() {}
}
