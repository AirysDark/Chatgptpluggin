package com.airysdark.pupii;

import android.app.Activity;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Color;
import android.os.Bundle;
import android.util.Base64;
import android.view.Gravity;
import android.widget.ArrayAdapter;
import android.widget.Button;
import android.widget.EditText;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.Spinner;
import android.widget.TextView;
import android.widget.Toast;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

public class ImageGeneratorActivity extends Activity {
    private final ExecutorService executor = Executors.newSingleThreadExecutor();
    private EditText endpointInput, modelInput, keyInput, promptInput;
    private Spinner sizeSpinner;
    private Button generateButton;
    private TextView status;
    private ImageView preview;

    @Override protected void onCreate(Bundle state) {
        super.onCreate(state);
        buildUi();
        String endpoint = getIntent().getStringExtra("endpoint");
        String model = getIntent().getStringExtra("model");
        String key = getIntent().getStringExtra("api_key");
        if (endpoint != null) endpointInput.setText(endpoint);
        if (model != null && !model.trim().isEmpty()) modelInput.setText(model);
        if (key != null) keyInput.setText(key);
    }

    private void buildUi() {
        ScrollView scroller = new ScrollView(this);
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setPadding(dp(16), dp(12), dp(16), dp(18));
        root.setBackgroundColor(Color.rgb(250, 247, 255));
        scroller.addView(root);
        setContentView(scroller);

        TextView title = new TextView(this);
        title.setText("🎨 Create an image");
        title.setTextSize(25);
        title.setTextColor(Color.rgb(72, 40, 120));
        root.addView(title);

        TextView note = new TextView(this);
        note.setText("Uses your configured image-generation API. Provider rules and model capabilities still apply. Use fictional adult subjects only for adult-themed prompts.");
        note.setTextSize(13);
        note.setPadding(0, dp(6), 0, dp(10));
        root.addView(note);

        endpointInput = field("API base URL (e.g. https://api.openai.com)", "https://api.openai.com");
        modelInput = field("Image model (provider-specific)", "gpt-image-1");
        keyInput = field("API key (not saved)", "");
        keyInput.setInputType(android.text.InputType.TYPE_CLASS_TEXT | android.text.InputType.TYPE_TEXT_VARIATION_PASSWORD);
        promptInput = field("Describe the image you want…", "");
        promptInput.setSingleLine(false);
        promptInput.setMinLines(3);
        promptInput.setGravity(Gravity.TOP | Gravity.START);
        root.addView(endpointInput);
        root.addView(modelInput);
        root.addView(keyInput);
        root.addView(promptInput);

        TextView sizeLabel = new TextView(this);
        sizeLabel.setText("Image size");
        sizeLabel.setPadding(0, dp(8), 0, dp(2));
        root.addView(sizeLabel);
        sizeSpinner = new Spinner(this);
        String[] sizes = {"1024x1024 (square)", "1536x1024 (landscape)", "1024x1536 (portrait)"};
        sizeSpinner.setAdapter(new ArrayAdapter<>(this, android.R.layout.simple_spinner_dropdown_item, sizes));
        root.addView(sizeSpinner);

        generateButton = new Button(this);
        generateButton.setText("Generate image");
        generateButton.setOnClickListener(v -> generate());
        root.addView(generateButton);

        status = new TextView(this);
        status.setText("Enter a prompt, model, and API key to begin.");
        status.setPadding(0, dp(8), 0, dp(8));
        root.addView(status);

        preview = new ImageView(this);
        preview.setAdjustViewBounds(true);
        preview.setScaleType(ImageView.ScaleType.FIT_CENTER);
        root.addView(preview, new LinearLayout.LayoutParams(-1, -2));
    }

    private EditText field(String hint, String value) {
        EditText edit = new EditText(this);
        edit.setText(value);
        edit.setHint(hint);
        edit.setTextSize(14);
        edit.setPadding(dp(10), dp(4), dp(10), dp(4));
        return edit;
    }

    private void generate() {
        final String endpoint = endpointInput.getText().toString().trim().replaceAll("/+$", "");
        final String model = modelInput.getText().toString().trim();
        final String key = keyInput.getText().toString().trim();
        final String prompt = promptInput.getText().toString().trim();
        final String[] sizes = {"1024x1024", "1536x1024", "1024x1536"};
        final String size = sizes[Math.max(0, sizeSpinner.getSelectedItemPosition())];

        if (endpoint.isEmpty() || model.isEmpty() || key.isEmpty() || prompt.isEmpty()) {
            status.setText("Fill in the endpoint, image model, API key, and prompt.");
            return;
        }
        if (!endpoint.startsWith("https://") && !endpoint.startsWith("http://")) {
            status.setText("The API base URL must start with https:// or http://.");
            return;
        }

        generateButton.setEnabled(false);
        status.setText("Generating… This may take a little while.");
        preview.setImageBitmap(null);

        executor.execute(() -> {
            HttpURLConnection connection = null;
            try {
                String url = endpoint.endsWith("/v1") ? endpoint + "/images/generations"
                        : endpoint + "/v1/images/generations";
                connection = (HttpURLConnection) new URL(url).openConnection();
                connection.setRequestMethod("POST");
                connection.setConnectTimeout(20000);
                connection.setReadTimeout(180000);
                connection.setDoOutput(true);
                connection.setRequestProperty("Authorization", "Bearer " + key);
                connection.setRequestProperty("Content-Type", "application/json; charset=utf-8");

                JSONObject body = new JSONObject();
                body.put("model", model);
                body.put("prompt", prompt);
                body.put("size", size);
                body.put("n", 1);
                byte[] request = body.toString().getBytes(StandardCharsets.UTF_8);
                try (OutputStream out = connection.getOutputStream()) {
                    out.write(request);
                }

                int code = connection.getResponseCode();
                InputStream responseStream = code >= 200 && code < 300
                        ? connection.getInputStream() : connection.getErrorStream();
                String response = readText(responseStream);
                if (code < 200 || code >= 300) {
                    throw new Exception("HTTP " + code + ": " + response);
                }

                JSONObject json = new JSONObject(response);
                JSONArray data = json.optJSONArray("data");
                if (data == null || data.length() == 0) {
                    throw new Exception("The API returned no image. Check that the selected model supports image generation.");
                }
                JSONObject first = data.getJSONObject(0);
                Bitmap bitmap;
                String encoded = first.optString("b64_json", "");
                if (!encoded.isEmpty()) {
                    byte[] bytes = Base64.decode(encoded, Base64.DEFAULT);
                    bitmap = BitmapFactory.decodeByteArray(bytes, 0, bytes.length);
                } else {
                    String imageUrl = first.optString("url", "");
                    if (imageUrl.isEmpty() || !(imageUrl.startsWith("https://") || imageUrl.startsWith("http://"))) {
                        throw new Exception("The API response contained neither b64_json nor a usable image URL.");
                    }
                    HttpURLConnection imageConnection = (HttpURLConnection) new URL(imageUrl).openConnection();
                    imageConnection.setConnectTimeout(20000);
                    imageConnection.setReadTimeout(90000);
                    try (InputStream imageStream = imageConnection.getInputStream()) {
                        bitmap = BitmapFactory.decodeStream(imageStream);
                    } finally {
                        imageConnection.disconnect();
                    }
                }
                if (bitmap == null) throw new Exception("The returned image could not be decoded.");
                final Bitmap result = bitmap;
                runOnUiThread(() -> {
                    preview.setImageBitmap(result);
                    status.setText("Image generated. Long-press is not required; the preview is shown below.");
                    generateButton.setEnabled(true);
                });
            } catch (Exception error) {
                final String message = error.getMessage() == null ? error.toString() : error.getMessage();
                runOnUiThread(() -> {
                    status.setText("Image generation failed: " + message);
                    generateButton.setEnabled(true);
                });
            } finally {
                if (connection != null) connection.disconnect();
            }
        });
    }

    private String readText(InputStream stream) throws Exception {
        if (stream == null) return "";
        try (InputStream in = stream; ByteArrayOutputStream out = new ByteArrayOutputStream()) {
            byte[] buffer = new byte[4096];
            int count;
            while ((count = in.read(buffer)) != -1) out.write(buffer, 0, count);
            return new String(out.toByteArray(), StandardCharsets.UTF_8);
        }
    }

    private int dp(int value) {
        return (int) (value * getResources().getDisplayMetrics().density + 0.5f);
    }

    @Override protected void onDestroy() {
        executor.shutdownNow();
        super.onDestroy();
    }
}
