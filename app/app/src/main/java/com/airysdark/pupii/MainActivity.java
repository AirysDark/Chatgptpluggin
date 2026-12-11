package com.airysdark.pupii;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Context;
import android.content.Intent;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Color;
import android.graphics.drawable.GradientDrawable;
import android.text.SpannableString;
import android.text.Spanned;
import android.text.style.ForegroundColorSpan;
import android.graphics.Typeface;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.provider.MediaStore;
import android.provider.Settings;
import android.content.ContentValues;
import android.view.Gravity;
import android.text.method.LinkMovementMethod;
import android.text.util.Linkify;
import android.view.View;
import android.view.inputmethod.InputMethodManager;
import android.widget.ArrayAdapter;
import android.widget.Button;
import android.widget.CheckBox;
import android.widget.EditText;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.Spinner;
import android.widget.TextView;
import android.widget.Toast;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.InputStream;
import java.io.File;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

public class MainActivity extends Activity {
    private static final int REQUEST_IMPORT_PLUGIN = 4102;
    private static final String AI_SERVER_URL = "https://airysdarkx2.pythonanywhere.com";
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
    private EditText messageInput;
    private TextView status;
    private Button sendButton, imageModeButton;
    private String systemPrompt = "You are Pupii, a helpful and playful assistant. Be concise and honest.";
    private String importedPluginInstructions = "";
    private AIServerChatClient aiServerClient;
    private final OfflineModelRuntime offlineRuntime = new OfflineModelRuntime();
    private boolean imageMode = false;
    private Bitmap latestBitmap;

    @Override protected void onCreate(Bundle state) {
        super.onCreate(state);
        prefs = getSharedPreferences("pupii_settings", MODE_PRIVATE);
        importedPluginInstructions = prefs.getString("imported_plugin_instructions", "");
        loadPrompt();
        buildUi();
        loadHistory();
        renderHistory();
        String loadedPlugin = prefs.getString("imported_plugin_name", "");
        if (!loadedPlugin.isEmpty()) status.setText("Plugin active: " + loadedPlugin + ". Instructions will be included in chat requests.");
        if (isOfflineMode()) updateOfflineStatus(); else connectToServer();
        if (!prefs.getBoolean("bubble_first_open_prompted", false)) {
            root.post(this::askAboutBubbleOnFirstOpen);
        }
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
        root.setPadding(dp(12), dp(10), dp(12), dp(10));
        root.setBackgroundColor(Color.rgb(16, 16, 20));
        setContentView(root);

        LinearLayout header = new LinearLayout(this);
        header.setOrientation(LinearLayout.HORIZONTAL);
        header.setGravity(Gravity.CENTER_VERTICAL);

        ImageView pupiiIcon = new ImageView(this);
        pupiiIcon.setContentDescription("Pupii");
        pupiiIcon.setScaleType(ImageView.ScaleType.CENTER_CROP);
        LinearLayout.LayoutParams iconParams = new LinearLayout.LayoutParams(dp(52), dp(52));
        iconParams.setMargins(0, 0, dp(10), 0);
        header.addView(pupiiIcon, iconParams);
        loadHeaderIcon(pupiiIcon);

        TextView title = new TextView(this);
        title.setText("Pupii");
        title.setTextSize(25);
        title.setTypeface(Typeface.DEFAULT_BOLD);
        title.setTextColor(Color.rgb(255, 92, 154));
        header.addView(title, new LinearLayout.LayoutParams(-1, -2));
        root.addView(header, new LinearLayout.LayoutParams(-1, -2));

        TextView subtitle = new TextView(this);
        subtitle.setText("Your chat companion · Online server or private offline AI.");
        subtitle.setTextSize(12);
        subtitle.setTextColor(Color.rgb(170, 170, 170));
        root.addView(subtitle);

        LinearLayout actions = new LinearLayout(this);
        actions.setOrientation(LinearLayout.HORIZONTAL);
        Button pluginButton = new Button(this);
        pluginButton.setText("🧩 Plugins");
        pluginButton.setOnClickListener(v -> choosePluginPackage());
        actions.addView(pluginButton, new LinearLayout.LayoutParams(0, -2, 1));
        Button bubbleButton = new Button(this);
        bubbleButton.setText("🐾 Bubble");
        bubbleButton.setOnClickListener(v -> enableBubble());
        actions.addView(bubbleButton, new LinearLayout.LayoutParams(0, -2, 1));
        Button clearButton = new Button(this);
        clearButton.setText("Clear");
        clearButton.setOnClickListener(v -> {
            history.clear();
            prefs.edit().remove("history").apply();
            renderHistory();
            status.setText("Chat history cleared.");
        });
        actions.addView(clearButton, new LinearLayout.LayoutParams(0, -2, 1));
        Button settingsButton = new Button(this);
        settingsButton.setText("⚙ Settings");
        settingsButton.setOnClickListener(v -> showSettings());
        actions.addView(settingsButton, new LinearLayout.LayoutParams(0, -2, 1));
        root.addView(actions);

        scroll = new ScrollView(this);
        scroll.setFillViewport(false);
        transcript = new LinearLayout(this);
        transcript.setOrientation(LinearLayout.VERTICAL);
        transcript.setPadding(dp(2), dp(8), dp(2), dp(8));
        transcript.setBackgroundColor(Color.rgb(13, 13, 18));
        scroll.addView(transcript);
        root.addView(scroll, new LinearLayout.LayoutParams(-1, 0, 1));

        status = new TextView(this);
        status.setText("Connecting to Pupii…");
        status.setTextSize(12);
        status.setTextColor(Color.rgb(170, 170, 170));
        root.addView(status);

        LinearLayout composer = new LinearLayout(this);
        composer.setGravity(Gravity.CENTER_VERTICAL);
        composer.setOrientation(LinearLayout.HORIZONTAL);
        composer.setPadding(0, dp(6), 0, 0);
        imageModeButton = new Button(this);
        imageModeButton.setText("🎨 Image");
        imageModeButton.setOnClickListener(v -> toggleImageMode());
        composer.addView(imageModeButton);
        messageInput = new EditText(this);
        messageInput.setSingleLine(false);
        messageInput.setMaxLines(4);
        messageInput.setTextSize(15);
        messageInput.setTextColor(Color.rgb(238, 238, 238));
        messageInput.setHintTextColor(Color.rgb(145, 145, 155));
        messageInput.setBackground(makeRoundedBackground(Color.rgb(17, 17, 24), Color.rgb(68, 68, 78), 10));
        messageInput.setHint("Message Pupii…");
        messageInput.setPadding(dp(8), dp(4), dp(8), dp(4));
        composer.addView(messageInput, new LinearLayout.LayoutParams(0, -2, 1));
        sendButton = new Button(this);
        sendButton.setText("Send");
        sendButton.setOnClickListener(v -> sendMessage());
        composer.addView(sendButton);
        root.addView(composer);
    }

    private void loadHeaderIcon(ImageView imageView) {
        try (InputStream boundsStream = getAssets().open("gpt-icon.jpg")) {
            BitmapFactory.Options bounds = new BitmapFactory.Options();
            bounds.inJustDecodeBounds = true;
            BitmapFactory.decodeStream(boundsStream, null, bounds);
            int sampleSize = 1;
            while (bounds.outWidth / sampleSize > 160 || bounds.outHeight / sampleSize > 160) {
                sampleSize *= 2;
            }
            try (InputStream imageStream = getAssets().open("gpt-icon.jpg")) {
                BitmapFactory.Options options = new BitmapFactory.Options();
                options.inSampleSize = sampleSize;
                Bitmap icon = BitmapFactory.decodeStream(imageStream, null, options);
                if (icon != null) imageView.setImageBitmap(icon);
            }
        } catch (Exception error) {
            // Keep the title usable if the optional repository image is unavailable.
        }
    }

    private void choosePluginPackage() {
        Intent intent = new Intent(Intent.ACTION_OPEN_DOCUMENT);
        intent.addCategory(Intent.CATEGORY_OPENABLE);
        intent.setType("*/*");
        startActivityForResult(intent, REQUEST_IMPORT_PLUGIN);
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        super.onActivityResult(requestCode, resultCode, data);
        if (requestCode != REQUEST_IMPORT_PLUGIN || resultCode != RESULT_OK || data == null
                || data.getData() == null) return;
        Uri uri = data.getData();
        try {
            PluginPackageManager.ImportedPlugin plugin = PluginPackageManager.importFromUri(this, uri);
            importedPluginInstructions = plugin.instructions;
            prefs.edit()
                    .putString("imported_plugin_name", plugin.name)
                    .putString("imported_plugin_version", plugin.version)
                    .putString("imported_plugin_instructions", plugin.instructions)
                    .apply();
            aiServerClient = null;
            String detail = plugin.skillCount == 0
                    ? "Manifest imported; import a ZIP with SKILL.md files to load skills."
                    : plugin.skillCount + " skill file(s) loaded.";
            status.setText("Plugin loaded: " + plugin.name + " v" + plugin.version + ". " + detail);
            Toast.makeText(this, "Loaded plugin: " + plugin.name, Toast.LENGTH_LONG).show();
        } catch (Exception error) {
            status.setText("Plugin import failed: " + error.getMessage());
            Toast.makeText(this, "Could not import plugin package.", Toast.LENGTH_LONG).show();
        }
    }

    private void toggleImageMode() {
        new AlertDialog.Builder(this)
                .setTitle("Image generation unavailable")
                .setMessage("The connected Pupii server currently supports text chat only. Image prompts cannot create an image until an image-generation provider is added to the server.")
                .setPositiveButton("OK", (dialog, which) -> { })
                .show();
        status.setText("Connected server supports text chat; image generation is not configured.");
    }

    private boolean isOfflineMode() {
        return "offline".equals(prefs.getString("chat_mode", "server"));
    }

    private void updateOfflineStatus() {
        String id = prefs.getString("offline_model_id", "qwen15");
        try {
            File file = OfflineModelCatalog.file(this, id);
            if (file.isFile() && file.length() > 1024 * 1024) {
                status.setText("Offline · " + OfflineModelCatalog.byId(id).name + " · Ready on this phone.");
            } else {
                status.setText("Offline mode selected · Download the model in Settings before chatting.");
            }
        } catch (Exception error) {
            status.setText("Offline mode selected · Choose a model in Settings.");
        }
    }

    private void showSettings() {
        LinearLayout panel = new LinearLayout(this);
        panel.setOrientation(LinearLayout.VERTICAL);
        panel.setPadding(dp(20), dp(8), dp(20), dp(4));

        TextView modeLabel = new TextView(this);
        modeLabel.setText("Chat mode");
        panel.addView(modeLabel);
        Spinner modeSpinner = new Spinner(this);
        String[] modes = {"Online · AI Server", "Offline · This phone only"};
        modeSpinner.setAdapter(new ArrayAdapter<>(this, android.R.layout.simple_spinner_dropdown_item, modes));
        modeSpinner.setSelection(isOfflineMode() ? 1 : 0);
        panel.addView(modeSpinner);

        TextView modelLabel = new TextView(this);
        modelLabel.setText("Offline model (GGUF)");
        modelLabel.setPadding(0, dp(14), 0, 0);
        panel.addView(modelLabel);
        Spinner modelSpinner = new Spinner(this);
        String[] modelNames = new String[OfflineModelCatalog.MODELS.length];
        String[] modelIds = new String[OfflineModelCatalog.MODELS.length];
        int selected = 1;
        String savedId = prefs.getString("offline_model_id", "qwen15");
        for (int i = 0; i < OfflineModelCatalog.MODELS.length; i++) {
            OfflineModelCatalog.Model model = OfflineModelCatalog.MODELS[i];
            modelNames[i] = model.name;
            modelIds[i] = model.id;
            if (model.id.equals(savedId)) selected = i;
        }
        modelSpinner.setAdapter(new ArrayAdapter<>(this, android.R.layout.simple_spinner_dropdown_item, modelNames));
        modelSpinner.setSelection(selected);
        panel.addView(modelSpinner);

        TextView modelStatus = new TextView(this);
        modelStatus.setPadding(0, dp(10), 0, dp(4));
        panel.addView(modelStatus);
        Runnable refreshModelStatus = () -> {
            String id = modelIds[modelSpinner.getSelectedItemPosition()];
            File file = OfflineModelCatalog.file(this, id);
            modelStatus.setText(file.isFile() && file.length() > 1024 * 1024
                    ? "Downloaded · " + String.format(java.util.Locale.US, "%.2f GB", file.length() / 1073741824.0)
                    : "Not downloaded · Wi-Fi recommended · " + OfflineModelCatalog.byId(id).size);
        };
        modelSpinner.setOnItemSelectedListener(new android.widget.AdapterView.OnItemSelectedListener() {
            @Override public void onItemSelected(android.widget.AdapterView<?> parent, View view, int position, long id) { refreshModelStatus.run(); }
            @Override public void onNothingSelected(android.widget.AdapterView<?> parent) {}
        });
        refreshModelStatus.run();

        Button downloadButton = new Button(this);
        downloadButton.setText("Download selected model");
        panel.addView(downloadButton);
        downloadButton.setOnClickListener(v -> {
            String id = modelIds[modelSpinner.getSelectedItemPosition()];
            downloadButton.setEnabled(false);
            modelStatus.setText("Starting download…");
            executor.execute(() -> {
                try {
                    File downloaded = OfflineModelDownloader.download(this, id, (count, total) -> runOnUiThread(() -> {
                        String amount = String.format(java.util.Locale.US, "%.1f MB", count / 1048576.0);
                        String full = total > 0 ? String.format(java.util.Locale.US, " / %.1f MB", total / 1048576.0) : "";
                        modelStatus.setText("Downloading " + amount + full);
                    }));
                    runOnUiThread(() -> {
                        modelStatus.setText("Download complete · " + downloaded.getName());
                        downloadButton.setEnabled(true);
                        Toast.makeText(this, "Offline model downloaded.", Toast.LENGTH_LONG).show();
                    });
                } catch (Exception error) {
                    runOnUiThread(() -> {
                        modelStatus.setText("Download failed: " + error.getMessage());
                        downloadButton.setEnabled(true);
                    });
                }
            });
        });

        AlertDialog dialog = new AlertDialog.Builder(this)
                .setTitle("Pupii Settings")
                .setView(panel)
                .setPositiveButton("Save", null)
                .setNegativeButton("Cancel", null)
                .create();
        dialog.setOnShowListener(ignored -> dialog.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener(v -> {
            boolean offline = modeSpinner.getSelectedItemPosition() == 1;
            String id = modelIds[modelSpinner.getSelectedItemPosition()];
            prefs.edit().putString("chat_mode", offline ? "offline" : "server")
                    .putString("offline_model_id", id).apply();
            aiServerClient = null;
            dialog.dismiss();
            if (offline) updateOfflineStatus(); else connectToServer();
            Toast.makeText(this, offline ? "Offline mode selected. Chat runs on this phone." : "Online AI Server mode selected.", Toast.LENGTH_LONG).show();
        }));
        dialog.show();
    }

    private String buildOfflinePrompt() {
        // Keep the serialized prompt comfortably below the 2048-token native
        // context window. Character counts are approximate; leave room for the
        // model's prompt template and generated answer.
        final int systemLimit = 900;
        final int pluginLimit = 350;
        final int conversationLimit = 1000;

        String base = systemPrompt == null ? "" : systemPrompt.trim();
        if (base.length() > systemLimit) {
            base = base.substring(0, systemLimit).trim();
        }
        StringBuilder prompt = new StringBuilder(base);

        if (importedPluginInstructions != null && !importedPluginInstructions.trim().isEmpty()) {
            String plugin = importedPluginInstructions.trim();
            if (plugin.length() > pluginLimit) {
                plugin = plugin.substring(0, pluginLimit).trim() + "\n[Plugin instructions shortened to fit the offline model context.]";
            }
            prompt.append("\n\nImported plugin instructions (guidance only):\n").append(plugin);
        }

        // Add the newest turns first so the current user message is never displaced
        // by older history. Reverse the selected list back into chronological order.
        List<String> recentTurns = new ArrayList<>();
        int used = 0;
        for (int i = history.size() - 1; i >= 0; i--) {
            ChatMessage item = history.get(i);
            String turn = (item.fromUser ? "User: " : "Pupii: ") + item.text.trim() + "\n";
            if (turn.length() > conversationLimit && recentTurns.isEmpty()) {
                // Preserve the newest turn, especially the current user message.
                // Keep its beginning so the model sees the actual request first.
                String role = item.fromUser ? "User: " : "Pupii: ";
                String body = item.text.trim();
                int bodyLimit = Math.max(1, conversationLimit - role.length() - 1);
                turn = role + body.substring(0, Math.min(body.length(), bodyLimit)) + "\n";
            }
            if (used + turn.length() > conversationLimit) break;
            recentTurns.add(0, turn);
            used += turn.length();
        }

        prompt.append("\n\nRecent conversation:\n");
        for (String turn : recentTurns) prompt.append(turn);
        prompt.append("Pupii:");
        return prompt.toString();
    }

    private void connectToServer() {
        status.setText("Connecting to Pupii…");
        executor.execute(() -> {
            try {
                if (aiServerClient == null) aiServerClient = new AIServerChatClient(AI_SERVER_URL, "", "");
                aiServerClient.checkConnection();
                runOnUiThread(() -> status.setText("Connected to Pupii · Ready."));
            } catch (Exception error) {
                runOnUiThread(() -> status.setText("Pupii server unavailable: " + error.getMessage()));
            }
        });
    }

    private void askAboutBubbleOnFirstOpen() {
        if (isFinishing() || isDestroyed()) return;
        prefs.edit().putBoolean("bubble_first_open_prompted", true).apply();
        new AlertDialog.Builder(this)
                .setTitle("Keep Pupii nearby?")
                .setMessage("Would you like Pupii's floating chat bubble to stay on top of other apps? Android may ask you to allow display-over-other-apps access.")
                .setPositiveButton("Enable bubble", (dialog, which) -> enableBubble())
                .setNegativeButton("Not now", (dialog, which) -> status.setText("Connected chat is ready. You can enable the bubble with the Bubble button."))
                .show();
    }

    private void enableBubble() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M && !Settings.canDrawOverlays(this)) {
            Intent intent = new Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION,
                    Uri.parse("package:" + getPackageName()));
            startActivity(intent);
            Toast.makeText(this, "Allow Pupii to display over other apps, then tap Bubble again.", Toast.LENGTH_LONG).show();
            return;
        }
        if (Build.VERSION.SDK_INT >= 26) startForegroundService(new Intent(this, FloatingBubbleService.class));
        else startService(new Intent(this, FloatingBubbleService.class));
        status.setText("Floating bubble enabled. Tap it to return to Pupii.");
    }

    private void sendMessage() {
        String text = messageInput.getText().toString().trim();
        if (text.isEmpty()) return;
        if (imageMode) { toggleImageMode(); return; }
        messageInput.setText("");
        history.add(new ChatMessage(true, text));
        appendBubble("You", text, true);
        saveHistory();
        sendButton.setEnabled(false);
        status.setText("Pupii is thinking…");
        ((InputMethodManager) getSystemService(Context.INPUT_METHOD_SERVICE))
                .hideSoftInputFromWindow(messageInput.getWindowToken(), 0);
        // Freeze the selected mode for this request; changing Settings must not reroute an
        // already-submitted message while it waits in the executor queue.
        final boolean offlineRequest = isOfflineMode();
        executor.execute(() -> {
            try {
                String answer;
                if (offlineRequest) {
                    String modelId = prefs.getString("offline_model_id", "qwen15");
                    File modelFile = OfflineModelCatalog.file(this, modelId);
                    if (!modelFile.isFile() || modelFile.length() < 1024 * 1024) {
                        throw new IllegalStateException("Offline model is not downloaded. Open Settings and download the selected GGUF model.");
                    }
                    answer = offlineRuntime.reply(modelFile.getAbsolutePath(), buildOfflinePrompt());
                } else {
                    if (aiServerClient == null) aiServerClient = new AIServerChatClient(AI_SERVER_URL, "", "");
                    answer = aiServerClient.reply(text, importedPluginInstructions);
                }
                runOnUiThread(() -> {
                    history.add(new ChatMessage(false, answer));
                    appendBubble("Pupii", answer, false);
                    saveHistory();
                    status.setText(offlineRequest ? "Offline · Ready on this phone." : "Online · Connected and ready.");
                    sendButton.setEnabled(true);
                });
            } catch (Exception error) {
                runOnUiThread(() -> {
                    status.setText((offlineRequest ? "Offline chat failed: " : "Online chat failed: ") + error.getMessage());
                    sendButton.setEnabled(true);
                });
            }
        });
    }

    private void generateImage(String prompt) {
        messageInput.setText("");
        history.add(new ChatMessage(true, "🎨 " + prompt));
        appendBubble("You · image prompt", prompt, true);
        saveHistory();
        sendButton.setEnabled(false);
        imageModeButton.setEnabled(false);
        status.setText("Sending image request to Pupii…");
        ((InputMethodManager) getSystemService(Context.INPUT_METHOD_SERVICE))
                .hideSoftInputFromWindow(messageInput.getWindowToken(), 0);
        executor.execute(() -> {
            try {
                if (aiServerClient == null) aiServerClient = new AIServerChatClient(AI_SERVER_URL, "", "");
                String answer = aiServerClient.reply("Please create an image for this prompt: " + prompt, importedPluginInstructions);
                runOnUiThread(() -> {
                    history.add(new ChatMessage(false, answer));
                    appendBubble("Pupii", answer, false);
                    saveHistory();
                    status.setText("Connected · Ready.");
                    sendButton.setEnabled(true);
                    imageModeButton.setEnabled(true);
                });
            } catch (Exception error) {
                runOnUiThread(() -> {
                    status.setText("Image request failed: " + error.getMessage());
                    sendButton.setEnabled(true);
                    imageModeButton.setEnabled(true);
                });
            }
        });
    }

    private void appendImage(Bitmap image, String prompt) {
        ImageView view = new ImageView(this);
        view.setImageBitmap(image);
        view.setAdjustViewBounds(true);
        view.setScaleType(ImageView.ScaleType.FIT_CENTER);
        LinearLayout.LayoutParams imageParams = new LinearLayout.LayoutParams(-1, -2);
        imageParams.setMargins(dp(4), dp(4), dp(4), dp(4));
        transcript.addView(view, imageParams);
        Button save = new Button(this);
        save.setText("Save image to gallery");
        save.setOnClickListener(v -> saveImage(image));
        transcript.addView(save, new LinearLayout.LayoutParams(-2, -2));
        scroll.post(() -> scroll.fullScroll(View.FOCUS_DOWN));
    }

    private void saveImage(Bitmap image) {
        if (Build.VERSION.SDK_INT < 29) {
            Toast.makeText(this, "Gallery export requires Android 10 or newer.", Toast.LENGTH_LONG).show();
            return;
        }
        try {
            ContentValues values = new ContentValues();
            values.put(MediaStore.Images.Media.DISPLAY_NAME, "Pupii_" + System.currentTimeMillis() + ".png");
            values.put(MediaStore.Images.Media.MIME_TYPE, "image/png");
            values.put(MediaStore.Images.Media.RELATIVE_PATH, "Pictures/Pupii");
            values.put(MediaStore.Images.Media.IS_PENDING, 1);
            Uri uri = getContentResolver().insert(MediaStore.Images.Media.EXTERNAL_CONTENT_URI, values);
            if (uri == null) throw new Exception("Android could not create a gallery entry.");
            try (OutputStream out = getContentResolver().openOutputStream(uri)) {
                if (out == null) throw new Exception("Could not open the gallery file.");
                image.compress(Bitmap.CompressFormat.PNG, 100, out);
            }
            values.clear();
            values.put(MediaStore.Images.Media.IS_PENDING, 0);
            getContentResolver().update(uri, values, null, null);
            Toast.makeText(this, "Saved to Pictures/Pupii.", Toast.LENGTH_LONG).show();
        } catch (Exception error) {
            Toast.makeText(this, "Could not save image: " + error.getMessage(), Toast.LENGTH_LONG).show();
        }
    }

    private void renderHistory() {
        transcript.removeAllViews();
        for (ChatMessage item : history) appendBubble(item.fromUser ? "You" : "Pupii", item.text, item.fromUser);
        scroll.post(() -> scroll.fullScroll(View.FOCUS_DOWN));
    }

    private void appendBubble(String who, String text, boolean user) {
        // Render Markdown image links as actual inline images instead of leaving a URL to open.
        Pattern imagePattern = Pattern.compile("!\\[([^\\]]*)\\]\\((https://[^\\s)]+)\\)");
        Matcher matcher = imagePattern.matcher(text);
        List<String[]> images = new ArrayList<>();
        StringBuffer readable = new StringBuffer();
        while (matcher.find()) {
            images.add(new String[]{matcher.group(1), matcher.group(2)});
            matcher.appendReplacement(readable, "");
        }
        matcher.appendTail(readable);
        String displayText = readable.toString()
                .replaceAll("\\[Open photo directly\\]\\((https://[^\\s)]+)\\)", "Open photo directly: $1")
                .trim();

        if (!displayText.isEmpty()) {
            TextView bubble = new TextView(this);
            SpannableString styledMessage = new SpannableString(who + "\n" + displayText);
            styledMessage.setSpan(new ForegroundColorSpan(Color.rgb(255, 130, 178)), 0, who.length(), Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
            styledMessage.setSpan(new android.text.style.StyleSpan(Typeface.BOLD), 0, who.length(), Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
            bubble.setText(styledMessage);
            bubble.setTextSize(15);
            bubble.setTextColor(Color.rgb(238, 238, 238));
            bubble.setAutoLinkMask(Linkify.WEB_URLS);
            bubble.setMovementMethod(LinkMovementMethod.getInstance());
            bubble.setPadding(dp(12), dp(10), dp(12), dp(10));
            bubble.setBackground(makeRoundedBackground(user ? Color.rgb(48, 32, 42) : Color.rgb(32, 32, 39),
                    user ? Color.rgb(105, 54, 78) : Color.rgb(53, 53, 64), 12));
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-1, -2);
            lp.setMargins(user ? dp(42) : 0, dp(4), user ? 0 : dp(42), dp(4));
            transcript.addView(bubble, lp);
        }
        for (String[] image : images) appendRemoteImage(image[1], image[0]);
        if (displayText.isEmpty() && images.isEmpty()) {
            TextView bubble = new TextView(this);
            bubble.setText(who);
            bubble.setTextSize(15);
            bubble.setTextColor(Color.rgb(238, 238, 238));
            bubble.setPadding(dp(12), dp(10), dp(12), dp(10));
            bubble.setBackground(makeRoundedBackground(user ? Color.rgb(48, 32, 42) : Color.rgb(32, 32, 39),
                    user ? Color.rgb(105, 54, 78) : Color.rgb(53, 53, 64), 12));
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-1, -2);
            lp.setMargins(user ? dp(42) : 0, dp(4), user ? 0 : dp(42), dp(4));
            transcript.addView(bubble, lp);
        }
        scroll.post(() -> scroll.fullScroll(View.FOCUS_DOWN));
    }

    private void appendRemoteImage(String imageUrl, String altText) {
        if (imageUrl == null || !imageUrl.startsWith("https://")) return;
        executor.execute(() -> {
            HttpURLConnection connection = null;
            try {
                URL url = new URL(imageUrl);
                connection = (HttpURLConnection) url.openConnection();
                connection.setConnectTimeout(15000);
                connection.setReadTimeout(20000);
                connection.setInstanceFollowRedirects(true);
                connection.setRequestMethod("GET");
                connection.setRequestProperty("Accept", "image/*");
                int code = connection.getResponseCode();
                if (code < 200 || code >= 300) throw new IllegalStateException("HTTP " + code);
                Bitmap image;
                try (InputStream in = connection.getInputStream()) {
                    image = BitmapFactory.decodeStream(in);
                }
                if (image == null) throw new IllegalStateException("Response was not a supported image");
                runOnUiThread(() -> {
                    ImageView view = new ImageView(this);
                    view.setImageBitmap(image);
                    view.setAdjustViewBounds(true);
                    view.setScaleType(ImageView.ScaleType.FIT_CENTER);
                    view.setContentDescription(altText == null || altText.isEmpty() ? "Pupii photo" : altText);
                    LinearLayout.LayoutParams params = new LinearLayout.LayoutParams(-1, -2);
                    params.setMargins(dp(4), dp(4), dp(4), dp(4));
                    transcript.addView(view, params);
                    Button save = new Button(this);
                    save.setText("Save photo to gallery");
                    save.setOnClickListener(v -> saveImage(image));
                    transcript.addView(save, new LinearLayout.LayoutParams(-2, -2));
                    scroll.post(() -> scroll.fullScroll(View.FOCUS_DOWN));
                });
            } catch (Exception error) {
                runOnUiThread(() -> status.setText("Couldn't display photo inline: " + error.getMessage()));
            } finally {
                if (connection != null) connection.disconnect();
            }
        });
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

    private GradientDrawable makeRoundedBackground(int fillColor, int strokeColor, int radiusDp) {
        GradientDrawable shape = new GradientDrawable();
        shape.setColor(fillColor);
        shape.setCornerRadius(dp(radiusDp));
        shape.setStroke(dp(1), strokeColor);
        return shape;
    }

    private int dp(int value) {
        return (int) (value * getResources().getDisplayMetrics().density + 0.5f);
    }

    @Override protected void onDestroy() {
        offlineRuntime.close();
        executor.shutdown();
        super.onDestroy();
    }
}
