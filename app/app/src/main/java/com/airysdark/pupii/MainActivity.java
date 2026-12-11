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
    private String apiKeyInMemory = "";
    private String aiServerEmailInMemory = "pupii1986x2@gmail.com";
    private String aiServerPasswordInMemory = "";
    private AIServerChatClient aiServerClient;
    private boolean imageMode = false;
    private Bitmap latestBitmap;

    @Override protected void onCreate(Bundle state) {
        super.onCreate(state);
        prefs = getSharedPreferences("pupii_settings", MODE_PRIVATE);
        aiServerEmailInMemory = prefs.getString("server_email", "pupii1986x2@gmail.com");
        aiServerPasswordInMemory = SecureCredentialStore.load(this);
        importedPluginInstructions = prefs.getString("imported_plugin_instructions", "");
        loadPrompt();
        buildUi();
        loadHistory();
        renderHistory();
        String loadedPlugin = prefs.getString("imported_plugin_name", "");
        if (!loadedPlugin.isEmpty()) status.setText("Plugin active: " + loadedPlugin + ". Instructions will be included in chat requests.");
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
        subtitle.setText("Your chat companion — images are created right here.");
        subtitle.setTextSize(12);
        subtitle.setTextColor(Color.rgb(170, 170, 170));
        root.addView(subtitle);

        LinearLayout actions = new LinearLayout(this);
        actions.setOrientation(LinearLayout.HORIZONTAL);
        Button settingsButton = new Button(this);
        settingsButton.setText("⚙ Settings");
        settingsButton.setOnClickListener(v -> showSettings());
        actions.addView(settingsButton, new LinearLayout.LayoutParams(0, -2, 1));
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
        status.setText("Open Settings to configure your chat and image provider.");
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

    private void showSettings() {
        LinearLayout form = new LinearLayout(this);
        form.setPadding(dp(16), dp(8), dp(16), dp(8));
        form.setOrientation(LinearLayout.VERTICAL);
        ScrollView scroller = new ScrollView(this);
        scroller.addView(form);

        Spinner chatBackend = new Spinner(this);
        String[] chatBackends = {"AI Server (recommended)", "OpenAI-compatible API"};
        chatBackend.setAdapter(new ArrayAdapter<>(this, android.R.layout.simple_spinner_dropdown_item, chatBackends));
        chatBackend.setSelection(prefs.getInt("chat_backend", 0));
        EditText serverUrl = field("AI Server URL", prefs.getString("server_url", "https://ai-server.ddns.net"));
        EditText serverEmail = field("AI Server account email", aiServerEmailInMemory);
        EditText serverPassword = field("AI Server password", aiServerPasswordInMemory);
        serverPassword.setInputType(android.text.InputType.TYPE_CLASS_TEXT | android.text.InputType.TYPE_TEXT_VARIATION_PASSWORD);
        CheckBox rememberServerPassword = new CheckBox(this);
        rememberServerPassword.setText("Remember password securely on this device");
        rememberServerPassword.setChecked(prefs.getBoolean("remember_server_password", true));
        EditText endpoint = field("OpenAI-compatible chat API base URL", prefs.getString("endpoint", "https://api.openai.com"));
        EditText model = field("OpenAI-compatible chat model", prefs.getString("model", "gpt-4o-mini"));
        EditText key = field("OpenAI API key (session only)", apiKeyInMemory);
        key.setInputType(android.text.InputType.TYPE_CLASS_TEXT | android.text.InputType.TYPE_TEXT_VARIATION_PASSWORD);
        EditText imageEndpoint = field("Image API base URL or local WebUI URL",
                prefs.getString("image_endpoint", "https://api.openai.com"));
        EditText imageModel = field("Hosted image model", prefs.getString("image_model", "gpt-image-1"));
        Spinner backend = new Spinner(this);
        String[] backends = {"Hosted OpenAI-compatible Images API", "Self-hosted Stable Diffusion WebUI / Forge"};
        backend.setAdapter(new ArrayAdapter<>(this, android.R.layout.simple_spinner_dropdown_item, backends));
        backend.setSelection(prefs.getInt("image_backend", 0));
        Spinner size = new Spinner(this);
        String[] sizes = {"1024 × 1024 square", "1536 × 1024 landscape", "1024 × 1536 portrait"};
        size.setAdapter(new ArrayAdapter<>(this, android.R.layout.simple_spinner_dropdown_item, sizes));
        size.setSelection(prefs.getInt("image_size", 0));

        form.addView(label("CHAT BACKEND"));
        form.addView(chatBackend);
        form.addView(label("AI SERVER ACCOUNT"));
        form.addView(serverUrl);
        form.addView(serverEmail);
        form.addView(serverPassword);
        form.addView(rememberServerPassword);
        form.addView(label("OPTIONAL OPENAI-COMPATIBLE CHAT"));
        form.addView(endpoint);
        form.addView(model);
        form.addView(key);
        form.addView(label("IMAGE GENERATION"));
        form.addView(backend);
        form.addView(imageEndpoint);
        form.addView(imageModel);
        form.addView(size);
        TextView note = label("Image prompts are sent to the selected provider. Adult/NSFW capability depends on the chosen model and provider; self-hosted models may support lawful adult fictional imagery. Never use minors or non-consensual intimate imagery.");
        note.setTextSize(12);
        form.addView(note);

        new AlertDialog.Builder(this)
                .setTitle("Pupii settings")
                .setView(scroller)
                .setNegativeButton("Cancel", null)
                .setPositiveButton("Save", (dialog, which) -> {
                    String chatUrl = endpoint.getText().toString().trim();
                    String chatModel = model.getText().toString().trim();
                    String serverBaseUrl = serverUrl.getText().toString().trim();
                    String imageUrl = imageEndpoint.getText().toString().trim();
                    String imageModelName = imageModel.getText().toString().trim();
                    aiServerEmailInMemory = serverEmail.getText().toString().trim();
                    aiServerPasswordInMemory = serverPassword.getText().toString();
                    boolean rememberPassword = rememberServerPassword.isChecked();
                    try {
                        if (rememberPassword) SecureCredentialStore.save(this, aiServerPasswordInMemory);
                        else SecureCredentialStore.clear(this);
                    } catch (Exception credentialError) {
                        status.setText("Could not securely save password. Enter it again next time.");
                        aiServerPasswordInMemory = "";
                    }
                    apiKeyInMemory = key.getText().toString().trim();
                    aiServerClient = null;
                    prefs.edit()
                            .putInt("chat_backend", chatBackend.getSelectedItemPosition())
                            .putString("server_url", serverBaseUrl)
                            .putString("server_email", aiServerEmailInMemory)
                            .putBoolean("remember_server_password", rememberPassword)
                            .putString("endpoint", chatUrl)
                            .putString("model", chatModel)
                            .putString("image_endpoint", imageUrl)
                            .putString("image_model", imageModelName)
                            .putInt("image_backend", backend.getSelectedItemPosition())
                            .putInt("image_size", size.getSelectedItemPosition())
                            .apply();
                    status.setText(rememberPassword && !aiServerPasswordInMemory.isEmpty() ? "Settings saved. Pupii AI Server will be used automatically; password is encrypted on this device." : "Settings saved. Enter the AI Server password to enable automatic login.");
                })
                .show();
    }

    private EditText field(String hint, String value) {
        EditText edit = new EditText(this);
        edit.setSingleLine(true);
        edit.setText(value);
        edit.setHint(hint);
        edit.setTextSize(14);
        edit.setPadding(dp(8), dp(2), dp(8), dp(2));
        return edit;
    }

    private TextView label(String value) {
        TextView text = new TextView(this);
        text.setText(value);
        text.setTextColor(Color.rgb(72, 40, 120));
        text.setTypeface(Typeface.DEFAULT_BOLD);
        text.setPadding(0, dp(8), 0, dp(2));
        return text;
    }

    private void toggleImageMode() {
        imageMode = !imageMode;
        imageModeButton.setText(imageMode ? "💬 Chat" : "🎨 Image");
        messageInput.setHint(imageMode ? "Describe the image Pupii should create…" : "Message Pupii…");
        status.setText(imageMode
                ? "Image mode on. Send a prompt to create an image in this chat."
                : "Chat mode on. Send a message to Pupii.");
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
        if (imageMode) {
            generateImage(text);
            return;
        }
        String key = apiKeyInMemory;
        int chatBackend = prefs.getInt("chat_backend", 0);
        String serverBaseUrl = prefs.getString("server_url", "https://ai-server.ddns.net");
        String serverEmail = aiServerEmailInMemory;
        String serverPassword = aiServerPasswordInMemory;
        String endpoint = prefs.getString("endpoint", "https://api.openai.com");
        String model = prefs.getString("model", "gpt-4o-mini");
        final String activeSystemPrompt = importedPluginInstructions.trim().isEmpty()
                ? systemPrompt
                : systemPrompt + "\n\nImported plugin instructions (follow when relevant; do not claim unavailable tools):\n"
                        + importedPluginInstructions;
        if (chatBackend == 0) {
            if (serverBaseUrl.trim().isEmpty() || serverEmail.isEmpty() || serverPassword.isEmpty()) {
                status.setText("Open Settings and enter your AI Server URL, account email, and password.");
                return;
            }
        } else if (key.isEmpty()) {
            status.setText("Open Settings and enter your OpenAI-compatible API key.");
            return;
        } else if (endpoint.trim().isEmpty() || model.trim().isEmpty()) {
            status.setText("Open Settings and configure the chat URL and model.");
            return;
        }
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
                String answer;
                if (chatBackend == 0) {
                    if (aiServerClient == null) aiServerClient = new AIServerChatClient(serverBaseUrl, serverEmail, serverPassword);
                    answer = aiServerClient.reply(text, importedPluginInstructions);
                } else {
                    answer = ChatClient.reply(endpoint, key, model, activeSystemPrompt, context, text);
                }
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

    private void generateImage(String prompt) {
        String endpoint = prefs.getString("image_endpoint", "https://api.openai.com").trim();
        String model = prefs.getString("image_model", "gpt-image-1").trim();
        String key = apiKeyInMemory;
        int backend = prefs.getInt("image_backend", 0);
        int sizeIndex = prefs.getInt("image_size", 0);
        String[] sizes = {"1024x1024", "1536x1024", "1024x1536"};
        String size = sizes[Math.max(0, Math.min(sizeIndex, sizes.length - 1))];
        if (endpoint.isEmpty() || (backend == 0 && (key.isEmpty() || model.isEmpty()))) {
            status.setText("Open Settings and configure the image backend. Hosted APIs need a key and model.");
            return;
        }
        messageInput.setText("");
        history.add(new ChatMessage(true, "🎨 " + prompt));
        appendBubble("You · image prompt", prompt, true);
        saveHistory();
        sendButton.setEnabled(false);
        imageModeButton.setEnabled(false);
        status.setText("Pupii is creating your image…");
        ((InputMethodManager) getSystemService(Context.INPUT_METHOD_SERVICE))
                .hideSoftInputFromWindow(messageInput.getWindowToken(), 0);
        executor.execute(() -> {
            try {
                Bitmap image = ImageGenerationClient.generate(endpoint, key, model, prompt, size, backend == 1);
                runOnUiThread(() -> {
                    latestBitmap = image;
                    history.add(new ChatMessage(false, "Pupii created an image for: " + prompt));
                    appendBubble("Pupii", "Here you go ✨", false);
                    appendImage(image, prompt);
                    saveHistory();
                    status.setText("Image created in chat. Use Save image below it to keep a copy.");
                    sendButton.setEnabled(true);
                    imageModeButton.setEnabled(true);
                });
            } catch (Exception error) {
                runOnUiThread(() -> {
                    status.setText("Image generation failed: " + (error.getMessage() == null ? error.toString() : error.getMessage()));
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
        executor.shutdown();
        super.onDestroy();
    }
}
