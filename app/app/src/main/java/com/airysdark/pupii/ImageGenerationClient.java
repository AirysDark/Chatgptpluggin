package com.airysdark.pupii;

import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.util.Base64;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;

final class ImageGenerationClient {
    static Bitmap generate(String baseUrl, String apiKey, String model, String prompt,
                           String size, boolean stableDiffusionWebUi) throws Exception {
        String base = baseUrl.trim().replaceAll("/+$", "");
        if (!(base.startsWith("https://") || base.startsWith("http://"))) {
            throw new IllegalArgumentException("Image endpoint must start with https:// or http://.");
        }
        String endpoint;
        if (stableDiffusionWebUi) {
            if (base.endsWith("/sdapi/v1/txt2img")) endpoint = base;
            else if (base.endsWith("/sdapi/v1")) endpoint = base + "/txt2img";
            else endpoint = base + "/sdapi/v1/txt2img";
        } else {
            if (apiKey == null || apiKey.trim().isEmpty()) {
                throw new IllegalArgumentException("Hosted image APIs need an API key.");
            }
            endpoint = base.endsWith("/v1") ? base + "/images/generations"
                    : base.endsWith("/v1/images/generations") ? base
                    : base + "/v1/images/generations";
        }

        HttpURLConnection connection = (HttpURLConnection) new URL(endpoint).openConnection();
        try {
            connection.setRequestMethod("POST");
            connection.setConnectTimeout(20000);
            connection.setReadTimeout(180000);
            connection.setDoOutput(true);
            connection.setRequestProperty("Content-Type", "application/json; charset=utf-8");
            if (!stableDiffusionWebUi) connection.setRequestProperty("Authorization", "Bearer " + apiKey.trim());

            JSONObject body = new JSONObject();
            body.put("prompt", prompt);
            if (stableDiffusionWebUi) {
                String[] dimensions = size.split("x");
                body.put("width", Integer.parseInt(dimensions[0]));
                body.put("height", Integer.parseInt(dimensions[1]));
                body.put("steps", 25);
                body.put("batch_size", 1);
            } else {
                body.put("model", model.trim());
                body.put("size", size);
                body.put("n", 1);
            }
            try (OutputStream out = connection.getOutputStream()) {
                out.write(body.toString().getBytes(StandardCharsets.UTF_8));
            }

            int code = connection.getResponseCode();
            InputStream stream = code >= 200 && code < 300
                    ? connection.getInputStream() : connection.getErrorStream();
            String response = readText(stream);
            if (code < 200 || code >= 300) throw new Exception("HTTP " + code + ": " + response);

            JSONObject json = new JSONObject(response);
            if (stableDiffusionWebUi) {
                JSONArray images = json.optJSONArray("images");
                if (images == null || images.length() == 0) {
                    throw new Exception("WebUI returned no image. Check its API and loaded model.");
                }
                return decodeBase64(images.getString(0));
            }

            JSONArray data = json.optJSONArray("data");
            if (data == null || data.length() == 0) {
                throw new Exception("Provider returned no image. Check the model and image API support.");
            }
            JSONObject first = data.getJSONObject(0);
            String encoded = first.optString("b64_json", "");
            if (!encoded.isEmpty()) return decodeBase64(encoded);

            String imageUrl = first.optString("url", "");
            if (!(imageUrl.startsWith("https://") || imageUrl.startsWith("http://"))) {
                throw new Exception("Image response contained neither b64_json nor a usable URL.");
            }
            HttpURLConnection imageConnection = (HttpURLConnection) new URL(imageUrl).openConnection();
            try {
                imageConnection.setConnectTimeout(20000);
                imageConnection.setReadTimeout(90000);
                try (InputStream imageStream = imageConnection.getInputStream()) {
                    Bitmap bitmap = BitmapFactory.decodeStream(imageStream);
                    if (bitmap == null) throw new Exception("Returned image could not be decoded.");
                    return bitmap;
                }
            } finally {
                imageConnection.disconnect();
            }
        } finally {
            connection.disconnect();
        }
    }

    private static Bitmap decodeBase64(String encoded) throws Exception {
        byte[] bytes = Base64.decode(encoded, Base64.DEFAULT);
        Bitmap bitmap = BitmapFactory.decodeByteArray(bytes, 0, bytes.length);
        if (bitmap == null) throw new Exception("Returned image could not be decoded.");
        return bitmap;
    }

    private static String readText(InputStream stream) throws Exception {
        if (stream == null) return "";
        try (InputStream in = stream; java.io.ByteArrayOutputStream out = new java.io.ByteArrayOutputStream()) {
            byte[] buffer = new byte[8192];
            int count;
            while ((count = in.read(buffer)) != -1) out.write(buffer, 0, count);
            return out.toString("UTF-8");
        }
    }

    private ImageGenerationClient() {}
}
