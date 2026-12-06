package com.airysdark.pupii;

import android.app.Activity;
import android.content.ContentValues;
import android.net.Uri;
import android.os.Build;
import android.provider.MediaStore;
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
    private Spinner sizeSpinner, styleSpinner, backendSpinner;
    private Button generateButton, saveButton;
    private Bitmap latestBitmap;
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
        note.setText("Choose a hosted Images API or a self-hosted Stable Diffusion WebUI/Forge endpoint. Hosted providers apply their own content rules. For adult-themed prompts, use fictional adults only.");
        note.setTextSize(13);
        note.setPadding(0, dp(6), 0, dp(10));
        root.addView(note);

        TextView backendLabel = new TextView(this);
        backendLabel.setText("Image backend");
        root.addView(backendLabel);
        backendSpinner = new Spinner(this);
        String[] backends = {"OpenAI-compatible Images API", "Stable Diffusion WebUI / Forge (local or self-hosted)"};
        backendSpinner.setAdapter(new ArrayAdapter<>(this, android.R.layout.simple_spinner_dropdown_item, backends));
        root.addView(backendSpinner);

        endpointInput = field("API base URL (e.g. https://api.openai.com)", "https://api.openai.com");
        modelInput = field("Image model (provider-specific)", "gpt-image-1");
        keyInput = field("API key (not saved)", "");
        keyInput.setInputType(android.text.InputType.TYPE_CLASS_TEXT | android.text.InputType.TYPE_TEXT_VARIATION_PASSWORD);
        backendSpinner.setOnItemSelectedListener(new android.widget.AdapterView.OnItemSelectedListener() {
            @Override public void onItemSelected(android.widget.AdapterView<?> parent, android.view.View view, int position, long id) {
                if (position == 1 && "https://api.openai.com".equals(endpointInput.getText().toString().trim())) {
                    endpointInput.setText("http://192.168.1.100:7860");
                    modelInput.setText("not used by Stable Diffusion WebUI");
                    keyInput.setHint("Optional (not used by local WebUI)");
                } else if (position == 0) {
                    if ("not used by Stable Diffusion WebUI".equals(modelInput.getText().toString().trim())) modelInput.setText("gpt-image-1");
                    keyInput.setHint("API key (not saved)");
                }
            }
            @Override public void onNothingSelected(android.widget.AdapterView<?> parent) {}
        });
        promptInput = field("Describe the image you want…", "");
        promptInput.setSingleLine(false);
        promptInput.setMinLines(3);
        promptInput.setGravity(Gravity.TOP | Gravity.START);
        root.addView(endpointInput);
        root.addView(modelInput);
        root.addView(keyInput);
        root.addView(promptInput);

        TextView styleLabel = new TextView(this);
        styleLabel.setText("Prompt style (optional)");
        styleLabel.setPadding(0, dp(8), 0, dp(2));
        root.addView(styleLabel);
        styleSpinner = new Spinner(this);
        String[] styles = {
                "No preset",
                "Photorealistic portrait",
                "Anime illustration",
                "Adult pin-up — fictional adult",
                "Lingerie fashion — fictional adult",
                "Artistic nude study — fictional adult"
        };
        styleSpinner.setAdapter(new ArrayAdapter<>(this, android.R.layout.simple_spinner_dropdown_item, styles));
        root.addView(styleSpinner);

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

        saveButton = new Button(this);
        saveButton.setText("Save image to gallery");
        saveButton.setEnabled(false);
        saveButton.setOnClickListener(v -> saveImage());
        root.addView(saveButton);

        status = new TextView(this);
        status.setText("Choose a backend and enter a prompt. Hosted APIs also need a model and API key.");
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
        final String prompt = buildPrompt(promptInput.getText().toString().trim(), styleSpinner.getSelectedItemPosition());
        final String[] sizes = {"1024x1024", "1536x1024", "1024x1536"};
        final String size = sizes[Math.max(0, sizeSpinner.getSelectedItemPosition())];

        boolean localWebUi = backendSpinner.getSelectedItemPosition() == 1;
        if (endpoint.isEmpty() || (!localWebUi && model.isEmpty()) || (!localWebUi && key.isEmpty()) || prompt.isEmpty()) {
            status.setText(localWebUi ? "Fill in the WebUI endpoint and prompt." : "Fill in the endpoint, image model, API key, and prompt.");
            return;
        }
        if (!endpoint.startsWith("https://") && !endpoint.startsWith("http://")) {
            status.setText("The API base URL must start with https:// or http://.");
            return;
        }

        generateButton.setEnabled(false);
        status.setText("Generating… This may take a little while.");
        preview.setImageBitmap(null);
        latestBitmap = null;
        saveButton.setEnabled(false);

        executor.execute(() -> {
            HttpURLConnection connection = null;
            try {
                String url;
                if (localWebUi) {
                    if (endpoint.endsWith("/sdapi/v1/txt2img")) url = endpoint;
                    else if (endpoint.endsWith("/sdapi/v1")) url = endpoint + "/txt2img";
                    else url = endpoint + "/sdapi/v1/txt2img";
                } else {
                    url = endpoint.endsWith("/v1") ? endpoint + "/images/generations"
                            : endpoint + "/v1/images/generations";
                }
                connection = (HttpURLConnection) new URL(url).openConnection();
                connection.setRequestMethod("POST");
                connection.setConnectTimeout(20000);
                connection.setReadTimeout(180000);
                connection.setDoOutput(true);
                if (!localWebUi) connection.setRequestProperty("Authorization", "Bearer " + key);
                connection.setRequestProperty("Content-Type", "application/json; charset=utf-8");

                JSONObject body = new JSONObject();
                body.put("prompt", prompt);
                if (localWebUi) {
                    String[] dimensions = size.split("x");
                    body.put("width", Integer.parseInt(dimensions[0]));
                    body.put("height", Integer.parseInt(dimensions[1]));
                    body.put("steps", 25);
                    body.put("batch_size", 1);
                } else {
                    body.put("model", model);
                    body.put("size", size);
                    body.put("n", 1);
                }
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
                Bitmap bitmap;
                if (localWebUi) {
                    JSONArray images = json.optJSONArray("images");
                    if (images == null || images.length() == 0) throw new Exception("WebUI returned no images. Check that txt2img API is enabled and a model is loaded.");
                    byte[] bytes = Base64.decode(images.getString(0), Base64.DEFAULT);
                    bitmap = BitmapFactory.decodeByteArray(bytes, 0, bytes.length);
                } else {
                    JSONArray data = json.optJSONArray("data");
                    if (data == null || data.length() == 0) {
                        throw new Exception("The API returned no image. Check that the selected model supports image generation.");
                    }
                    JSONObject first = data.getJSONObject(0);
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
                }
                if (bitmap == null) throw new Exception("The returned image could not be decoded.");
                final Bitmap result = bitmap;
                runOnUiThread(() -> {
                    latestBitmap = result;
                    preview.setImageBitmap(result);
                    status.setText("Image generated. Tap Save image to gallery to keep a copy.");
                    saveButton.setEnabled(true);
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


    private String buildPrompt(String userPrompt, int style) {
        String prefix;
        switch (style) {
            case 1:
                prefix = "Photorealistic portrait photography, natural lighting, detailed textures. ";
                break;
            case 2:
                prefix = "High-quality anime illustration, expressive composition, polished colors. ";
                break;
            case 3:
                prefix = "Tasteful retro pin-up illustration featuring a clearly adult fictional character, non-coercive pose. ";
                break;
            case 4:
                prefix = "Fashion editorial featuring a clearly adult fictional model wearing lingerie, tasteful studio lighting, non-coercive pose. ";
                break;
            case 5:
                prefix = "Fine-art figure study of a clearly adult fictional model, classical artistic composition. ";
                break;
            default:
                prefix = "";
        }
        return prefix + userPrompt;
    }

    private void saveImage() {
        if (latestBitmap == null) {
            status.setText("Generate an image before saving.");
            return;
        }
        if (Build.VERSION.SDK_INT < 29) {
            status.setText("Gallery export currently requires Android 10 or newer.");
            return;
        }
        try {
            String fileName = "Pupii_" + System.currentTimeMillis() + ".png";
            ContentValues values = new ContentValues();
            values.put(MediaStore.Images.Media.DISPLAY_NAME, fileName);
            values.put(MediaStore.Images.Media.MIME_TYPE, "image/png");
            values.put(MediaStore.Images.Media.RELATIVE_PATH, "Pictures/Pupii");
            values.put(MediaStore.Images.Media.IS_PENDING, 1);
            Uri uri = getContentResolver().insert(MediaStore.Images.Media.EXTERNAL_CONTENT_URI, values);
            if (uri == null) throw new Exception("Android could not create a gallery entry.");
            try (OutputStream out = getContentResolver().openOutputStream(uri)) {
                if (out == null || !latestBitmap.compress(Bitmap.CompressFormat.PNG, 100, out)) {
                    getContentResolver().delete(uri, null, null);
                    throw new Exception("Could not write the image.");
                }
            }
            ContentValues complete = new ContentValues();
            complete.put(MediaStore.Images.Media.IS_PENDING, 0);
            getContentResolver().update(uri, complete, null, null);
            status.setText("Saved to Pictures/Pupii.");
            Toast.makeText(this, "Image saved to gallery", Toast.LENGTH_SHORT).show();
        } catch (Exception error) {
            status.setText("Could not save image: " + error.getMessage());
        }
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
