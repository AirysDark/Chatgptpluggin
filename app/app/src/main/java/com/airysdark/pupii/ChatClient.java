package com.airysdark.pupii;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.BufferedReader;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.List;

final class ChatClient {
    static String reply(String baseUrl, String apiKey, String model,
                        String systemPrompt, List<MainActivity.ChatMessage> history,
                        String newMessage) throws Exception {
        String normalized = baseUrl.trim().replaceAll("/+$", "");
        if (normalized.isEmpty()) throw new IllegalArgumentException("Enter an API base URL.");
        if (apiKey.trim().isEmpty()) throw new IllegalArgumentException("Enter your API key.");
        if (model.trim().isEmpty()) throw new IllegalArgumentException("Enter a model name.");

        String endpoint = normalized.endsWith("/chat/completions")
                ? normalized : normalized + "/v1/chat/completions";
        JSONObject body = new JSONObject();
        body.put("model", model.trim());
        body.put("temperature", 0.8);
        JSONArray messages = new JSONArray();
        messages.put(new JSONObject().put("role", "system").put("content", systemPrompt));
        for (MainActivity.ChatMessage item : history) {
            messages.put(new JSONObject()
                    .put("role", item.fromUser ? "user" : "assistant")
                    .put("content", item.text));
        }
        messages.put(new JSONObject().put("role", "user").put("content", newMessage));
        body.put("messages", messages);

        HttpURLConnection connection = (HttpURLConnection) new URL(endpoint).openConnection();
        try {
            connection.setRequestMethod("POST");
            connection.setConnectTimeout(20000);
            connection.setReadTimeout(60000);
            connection.setDoOutput(true);
            connection.setRequestProperty("Content-Type", "application/json; charset=utf-8");
            connection.setRequestProperty("Authorization", "Bearer " + apiKey.trim());
            byte[] payload = body.toString().getBytes(StandardCharsets.UTF_8);
            try (OutputStream output = connection.getOutputStream()) {
                output.write(payload);
            }
            int status = connection.getResponseCode();
            InputStream stream = status >= 200 && status < 300
                    ? connection.getInputStream() : connection.getErrorStream();
            StringBuilder response = new StringBuilder();
            try (BufferedReader reader = new BufferedReader(new InputStreamReader(stream, StandardCharsets.UTF_8))) {
                String line;
                while ((line = reader.readLine()) != null) response.append(line);
            }
            if (status < 200 || status >= 300) {
                throw new IllegalStateException("API returned HTTP " + status + ": " + response);
            }
            JSONObject parsed = new JSONObject(response.toString());
            return parsed.getJSONArray("choices").getJSONObject(0)
                    .getJSONObject("message").getString("content").trim();
        } finally {
            connection.disconnect();
        }
    }

    private ChatClient() {}
}
