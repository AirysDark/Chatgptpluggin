package com.airysdark.pupii;

import android.app.Activity;
import android.content.Intent;
import android.graphics.Color;
import android.graphics.Typeface;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.provider.Settings;
import android.text.InputType;
import android.view.Gravity;
import android.view.View;
import android.view.inputmethod.InputMethodManager;
import android.content.Context;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

public class MainActivity extends Activity {
    static final class ChatMessage {
        final boolean fromUser;
        final String text;
        ChatMessage(boolean fromUser, String text) { this.fromUser = fromUser; this.text = text; }
    }

    private final List<ChatMessage> history = new ArrayList<>();
    private final ExecutorService executor = Executors.newSingleThreadExecutor();
    private android.content.SharedPreferences prefs;
    private LinearLayout root, transcript;
    private ScrollView scroll;
    private EditText endpointInput, modelInput, keyInput, messageInput;
    private TextView status;
    private Button sendButton;
    private String systemPrompt = "You are Pupii, a helpful and playful assistant. Be concise and honest.";

    @Override protected void onCreate(Bundle state) {
        super.onCreate(state);
        prefs = getSharedPreferences("pupii_settings", MODE_PRIVATE);
        loadPrompt();
        buildUi();
        loadHistory();
        renderHistory();
    }

    private void loadPrompt() {
        try (InputStream in = getAssets().open("pupii_system_prompt.txt")) {
            byte[] data = new byte[in.available()];
            int count = in.read(data);
            if (count > 0) systemPrompt = new String(data, 0, count, StandardCharsets.UTF_8);
        } catch (Exception ignored) {}
    }

    private void buildUi() {
        root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setPadding(dp(16), dp(12), dp(16), dp(12));
        root.setBackgroundColor(Color.rgb(250, 247, 255));
        setContentView(root);

        TextView title = new TextView(this);
        title.setText("🐾 Pupii");
        title.setTextSize(26);
        title.setTypeface(Typeface.DEFAULT_BOLD);
        title.setTextColor(Color.rgb(72, 40, 120));
        root.addView(title, new LinearLayout.LayoutParams(-1, -2));

        TextView hint = new TextView(this);
        hint.setText("Standalone chat • settings and history stay on this device");
        hint.setTextSize(12);
        root.addView(hint);

        endpointInput = field("API base URL (e.g. https://api.openai.com)", prefs.getString("endpoint", "https://api.openai.com"));
        modelInput = field("Model (e.g. gpt-4o-mini)", prefs.getString("model", "gpt-4o-mini"));
        keyInput = field("API key (not saved)", "");
        keyInput.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_PASSWORD);
        root.addView(endpointInput);
        root.addView(modelInput);
        root.addView(keyInput);

        LinearLayout actions = new LinearLayout(this);
        actions.setOrientation(LinearLayout.HORIZONTAL);
        Button bubbleButton = new Button(this);
        bubbleButton.setText("Enable chat bubble");
        bubbleButton.setOnClickListener(v -> enableBubble());
        actions.addView(bubbleButton, new LinearLayout.LayoutParams(0, -2, 1));
        Button clearButton = new Button(this);
        clearButton.setText("Clear history");
        clearButton.setOnClickListener(v -> {
            history.clear();
            prefs.edit().remove("history").apply();
            renderHistory();
            status.setText("Chat history cleared.");
        });
        actions.addView(clearButton, new LinearLayout.LayoutParams(0, -2, 1));
        root.addView(actions);

        Button imageButton = new Button(this);
        imageButton.setText("🎨 Create image");
        imageButton.setOnClickListener(v -> {
            Intent intent = new Intent(this, ImageGeneratorActivity.class);
            intent.putExtra("endpoint", endpointInput.getText().toString().trim());
            intent.putExtra("model", "gpt-image-1");
            intent.putExtra("api_key", keyInput.getText().toString());
            startActivity(intent);
        });
        root.addView(imageButton, new LinearLayout.LayoutParams(-1, -2));

        scroll = new ScrollView(this);
        scroll.setFillViewport(false);
        transcript = new LinearLayout(this);
        transcript.setOrientation(LinearLayout.VERTICAL);
        transcript.setPadding(0, dp(8), 0, dp(8));
        scroll.addView(transcript);
        root.addView(scroll, new LinearLayout.LayoutParams(-1, 0, 1));

        status = new TextView(this);
        status.setText("Enter your API key to send a message. The key is not saved.");
        status.setTextSize(12);
        root.addView(status);

        LinearLayout composer = new LinearLayout(this);
        composer.setGravity(Gravity.CENTER_VERTICAL);
        messageInput = field("Message Pupii…", "");
        composer.addView(messageInput, new LinearLayout.LayoutParams(0, -2, 1));
        sendButton = new Button(this);
        sendButton.setText("Send");
        sendButton.setOnClickListener(v -> sendMessage());
        composer.addView(sendButton);
        root.addView(composer);
    }

    private EditText field(String hint, String value) {
        EditText edit = new EditText(this);
        edit.setSingleLine(true);
        edit.setText(value);
        edit.setHint(hint);
        edit.setTextSize(14);
        edit.setPadding(dp(10), dp(4), dp(10), dp(4));
        return edit;
    }

    private void enableBubble() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M && !Settings.canDrawOverlays(this)) {
            Intent intent = new Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION,
                    Uri.parse("package:" + getPackageName()));
            startActivity(intent);
            Toast.makeText(this, "Allow Pupii to display over other apps, then tap Enable chat bubble again.", Toast.LENGTH_LONG).show();
            return;
        }
        if (Build.VERSION.SDK_INT >= 26) startForegroundService(new Intent(this, FloatingBubbleService.class));
        else startService(new Intent(this, FloatingBubbleService.class));
        status.setText("Floating bubble enabled. Drag it to move; tap to open Pupii.");
    }

    private void sendMessage() {
        String text = messageInput.getText().toString().trim();
        String key = keyInput.getText().toString().trim();
        if (text.isEmpty()) return;
        if (key.isEmpty()) {
            status.setText("Enter an API key first. It is used for this session only.");
            return;
        }
        String endpoint = endpointInput.getText().toString().trim();
        String model = modelInput.getText().toString().trim();
        prefs.edit().putString("endpoint", endpoint).putString("model", model).apply();
        messageInput.setText("");
        history.add(new ChatMessage(true, text));
        appendBubble("You", text, true);
        saveHistory();
        sendButton.setEnabled(false);
        status.setText("Pupii is thinking…");
        ((InputMethodManager) getSystemService(Context.INPUT_METHOD_SERVICE))
                .hideSoftInputFromWindow(messageInput.getWindowToken(), 0);
        List<ChatMessage> context = new ArrayList<>(history);
        context.remove(context.size() - 1);
        executor.execute(() -> {
            try {
                String answer = ChatClient.reply(endpoint, key, model, systemPrompt, context, text);
                runOnUiThread(() -> {
                    history.add(new ChatMessage(false, answer));
                    appendBubble("Pupii", answer, false);
                    saveHistory();
                    status.setText("Ready.");
                    sendButton.setEnabled(true);
                });
            } catch (Exception error) {
                runOnUiThread(() -> {
                    status.setText("Request failed: " + error.getMessage());
                    sendButton.setEnabled(true);
                });
            }
        });
    }

    private void renderHistory() {
        transcript.removeAllViews();
        for (ChatMessage item : history) appendBubble(item.fromUser ? "You" : "Pupii", item.text, item.fromUser);
        scroll.post(() -> scroll.fullScroll(View.FOCUS_DOWN));
    }

    private void appendBubble(String who, String text, boolean user) {
        TextView bubble = new TextView(this);
        bubble.setText(who + "\n" + text);
        bubble.setTextSize(15);
        bubble.setTextColor(Color.rgb(38, 32, 45));
        bubble.setPadding(dp(12), dp(9), dp(12), dp(9));
        bubble.setBackgroundColor(user ? Color.rgb(225, 211, 255) : Color.WHITE);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-1, -2);
        lp.setMargins(0, dp(4), 0, dp(4));
        transcript.addView(bubble, lp);
        scroll.post(() -> scroll.fullScroll(View.FOCUS_DOWN));
    }

    private void saveHistory() {
        try {
            JSONArray array = new JSONArray();
            for (ChatMessage item : history) {
                array.put(new JSONObject().put("user", item.fromUser).put("text", item.text));
            }
            prefs.edit().putString("history", array.toString()).apply();
        } catch (Exception ignored) {}
    }

    private void loadHistory() {
        String raw = prefs.getString("history", "[]");
        try {
            JSONArray array = new JSONArray(raw);
            for (int i = 0; i < array.length(); i++) {
                JSONObject item = array.getJSONObject(i);
                history.add(new ChatMessage(item.getBoolean("user"), item.getString("text")));
            }
        } catch (Exception ignored) {
            history.clear();
        }
    }

    private int dp(int value) {
        return (int) (value * getResources().getDisplayMetrics().density + 0.5f);
    }

    @Override protected void onDestroy() {
        executor.shutdown();
        super.onDestroy();
    }
}
