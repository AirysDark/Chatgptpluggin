package com.airysdark.pupii;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.BufferedReader;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.net.SocketTimeoutException;
import java.nio.charset.StandardCharsets;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** Native client for the AI-Server session API (not an OpenAI-compatible endpoint). */
final class AIServerChatClient {
    private final String baseUrl;
    private final String email;
    private final String password;
    private final Map<String, String> cookies = new LinkedHashMap<>();
    private String conversationId;

    AIServerChatClient(String baseUrl, String email, String password) {
        this.baseUrl = baseUrl.trim().replaceAll("/+$", "");
        this.email = email == null ? "" : email.trim();
        this.password = password == null ? "" : password;
        if (!(this.baseUrl.startsWith("https://") || this.baseUrl.startsWith("http://"))) {
            throw new IllegalArgumentException("AI Server URL must start with https:// or http://.");
        }
    }

    synchronized String reply(String message, String pluginInstructions) throws Exception {
        if (message == null || message.trim().isEmpty()) {
            throw new IllegalArgumentException("Message cannot be empty.");
        }
        if (conversationId == null) initializeSession();
        String submittedMessage = message.trim();
        if (pluginInstructions != null && !pluginInstructions.trim().isEmpty()) {
            // AI-Server's current /chat API accepts a user message rather than a system-role
            // message. Include imported skill guidance as explicit context without changing
            // the server implementation; the server still decides which tools are available.
            submittedMessage = "Apply these imported plugin instructions where relevant. Do not claim tools or capabilities that are not available.\n\n"
                    + pluginInstructions.trim() + "\n\nUser message:\n" + submittedMessage;
        }
        JSONObject result = post("/chat", new JSONObject()
                .put("message", submittedMessage)
                .put("conversation_id", conversationId));
        String answer = result.optString("reply", "").trim();
        if (answer.isEmpty()) answer = "The AI Server returned an empty reply.";
        String imagePath = result.optString("image", "");
        String imageUrl = resolveImageUrl(imagePath);
        if (!imageUrl.isEmpty()) {
            answer += "\n\n![Pupii](" + imageUrl + ")\n\n[Open photo directly](" + imageUrl + ")";
        }
        String returnedConversation = result.optString("conversation_id", "");
        if (!returnedConversation.isEmpty()) conversationId = returnedConversation;
        return answer;
    }

    private void initializeSession() throws Exception {
        // The app uses the server's shared Pupii chat without a per-user login.
        request("GET", "/api/health", null);
        JSONObject chatList = request("GET", "/api/chats", null);
        JSONArray chats = chatList.optJSONArray("chats");
        if (chats != null) {
            for (int i = 0; i < chats.length(); i++) {
                JSONObject candidate = chats.optJSONObject(i);
                if (candidate != null && "pupii".equalsIgnoreCase(candidate.optString("title", "").trim())) {
                    conversationId = candidate.optString("conversation_id", "");
                    if (!conversationId.isEmpty()) break;
                }
            }
        }
        if (!conversationId.isEmpty()) cookies.put("AI_chat", conversationId);
    }

    private String resolveImageUrl(String path) {
        if (path == null || path.trim().isEmpty()) return "";
        String value = path.trim();
        if (value.startsWith("/users/")) return baseUrl + value;
        if (value.startsWith(baseUrl + "/users/")) return value;
        return "";
    }

    private JSONObject get(String path) throws Exception {
        return request("GET", path, null);
    }

    private JSONObject post(String path, JSONObject body) throws Exception {
        return request("POST", path, body);
    }

    private JSONObject request(String method, String path, JSONObject body) throws Exception {
        if (!path.startsWith("/") || path.startsWith("//")) {
            throw new IllegalArgumentException("Invalid AI Server API path.");
        }
        HttpURLConnection connection = (HttpURLConnection) new URL(baseUrl + path).openConnection();
        try {
            connection.setRequestMethod(method);
            connection.setConnectTimeout(20000);
            connection.setReadTimeout(300000);
            connection.setRequestProperty("Accept", "application/json");
            if (!cookies.isEmpty()) {
                StringBuilder header = new StringBuilder();
                for (Map.Entry<String, String> entry : cookies.entrySet()) {
                    if (header.length() > 0) header.append("; ");
                    header.append(entry.getKey()).append("=").append(entry.getValue());
                }
                connection.setRequestProperty("Cookie", header.toString());
            }
            if (body != null) {
                connection.setDoOutput(true);
                connection.setRequestProperty("Content-Type", "application/json; charset=utf-8");
                byte[] bytes = body.toString().getBytes(StandardCharsets.UTF_8);
                try (OutputStream out = connection.getOutputStream()) {
                    out.write(bytes);
                }
            }
            int code = connection.getResponseCode();
            for (Map.Entry<String, List<String>> header : connection.getHeaderFields().entrySet()) {
                if (header.getKey() == null || !header.getKey().equalsIgnoreCase("Set-Cookie")
                        || header.getValue() == null) continue;
                for (String setCookie : header.getValue()) {
                    if (setCookie == null) continue;
                    String pair = setCookie.split(";", 2)[0];
                    int equals = pair.indexOf('=');
                    if (equals > 0) {
                        String name = pair.substring(0, equals).trim();
                        String value = pair.substring(equals + 1).trim();
                        if (value.isEmpty()) cookies.remove(name);
                        else cookies.put(name, value);
                    }
                }
            }
            InputStream stream = code >= 200 && code < 300
                    ? connection.getInputStream() : connection.getErrorStream();
            StringBuilder text = new StringBuilder();
            if (stream != null) {
                try (BufferedReader reader = new BufferedReader(
                        new InputStreamReader(stream, StandardCharsets.UTF_8))) {
                    String line;
                    while ((line = reader.readLine()) != null) text.append(line);
                }
            }
            JSONObject json;
            try {
                json = text.length() == 0 ? new JSONObject() : new JSONObject(text.toString());
            } catch (Exception parseError) {
                throw new IllegalStateException("AI Server returned an unexpected response (HTTP "
                        + code + ").", parseError);
            }
            if (code < 200 || code >= 300) {
                throw new IllegalStateException("AI Server HTTP " + code + ": "
                        + json.optString("error", json.optString("message", text.toString())));
            }
            return json;
        } catch (SocketTimeoutException timeout) {
            throw new IllegalStateException(
                    "Timed out waiting for AI Server at " + path
                            + ". Pupii may still be processing the message. Check the existing chat before retrying to avoid sending it twice.",
                    timeout);
        } finally {
            connection.disconnect();
        }
    }
}
