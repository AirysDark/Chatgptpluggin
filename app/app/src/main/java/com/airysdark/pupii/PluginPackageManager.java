package com.airysdark.pupii;

import android.content.ContentResolver;
import android.content.Context;
import android.net.Uri;

import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.zip.ZipEntry;
import java.util.zip.ZipInputStream;

/**
 * Imports declarative Agent Skills plugin packages. Imported content is treated as
 * instructions only; this class never executes code contained in a plugin.
 */
final class PluginPackageManager {
    private static final int MAX_FILE_BYTES = 2 * 1024 * 1024;
    private static final int MAX_INSTRUCTIONS_CHARS = 24000;

    static final class ImportedPlugin {
        final String name;
        final String version;
        final String instructions;
        final int skillCount;

        ImportedPlugin(String name, String version, String instructions, int skillCount) {
            this.name = name;
            this.version = version;
            this.instructions = instructions;
            this.skillCount = skillCount;
        }
    }

    static ImportedPlugin importFromUri(Context context, Uri uri) throws Exception {
        ContentResolver resolver = context.getContentResolver();
        String nameHint = uri.getLastPathSegment() == null ? "" : uri.getLastPathSegment();
        String mime = resolver.getType(uri);
        boolean zip = nameHint.toLowerCase(Locale.ROOT).endsWith(".zip")
                || (mime != null && (mime.equalsIgnoreCase("application/zip")
                || mime.equalsIgnoreCase("application/x-zip-compressed")));
        if (!zip) {
            // Some Android document providers report a generic MIME type and an opaque URI.
            try (InputStream probe = resolver.openInputStream(uri)) {
                if (probe == null) throw new IllegalArgumentException("Could not open the plugin file.");
                int first = probe.read();
                int second = probe.read();
                zip = first == 0x50 && second == 0x4b;
            }
        }

        JSONObject manifest;
        List<String> skillTexts = new ArrayList<>();
        if (zip) {
            byte[] manifestBytes = null;
            int totalBytes = 0;
            try (InputStream raw = resolver.openInputStream(uri);
                 ZipInputStream input = new ZipInputStream(raw)) {
                if (raw == null) throw new IllegalArgumentException("Could not open the plugin file.");
                ZipEntry entry;
                byte[] buffer = new byte[8192];
                while ((entry = input.getNextEntry()) != null) {
                    String path = entry.getName().replace('\\', '/');
                    if (entry.isDirectory()) continue;
                    if (path.startsWith("/") || path.contains("../") || path.equals("..")) {
                        throw new IllegalArgumentException("Plugin ZIP contains an unsafe file path.");
                    }
                    boolean isManifest = path.equals("plugin.json") || path.endsWith("/plugin.json");
                    boolean isSkill = path.toLowerCase(Locale.ROOT).endsWith("/skill.md")
                            || path.equalsIgnoreCase("SKILL.md");
                    if (!isManifest && !isSkill) continue;
                    ByteArrayOutputStream bytes = new ByteArrayOutputStream();
                    int read;
                    while ((read = input.read(buffer)) != -1) {
                        totalBytes += read;
                        if (totalBytes > MAX_FILE_BYTES) {
                            throw new IllegalArgumentException("Plugin package is too large (2 MB maximum).");
                        }
                        bytes.write(buffer, 0, read);
                    }
                    String text = new String(bytes.toByteArray(), StandardCharsets.UTF_8);
                    if (isManifest && (path.equals("plugin.json") || manifestBytes == null)) {
                        // Prefer the package-root manifest over any nested example manifest.
                        if (path.equals("plugin.json")) manifestBytes = bytes.toByteArray();
                        else if (manifestBytes == null) manifestBytes = bytes.toByteArray();
                    } else if (isSkill && skillTexts.size() < 20) {
                        skillTexts.add("### " + path + "\n" + text);
                    }
                }
            }
            if (manifestBytes == null) {
                throw new IllegalArgumentException("Plugin ZIP must contain plugin.json.");
            }
            manifest = new JSONObject(new String(manifestBytes, StandardCharsets.UTF_8));
        } else {
            byte[] data;
            try (InputStream input = resolver.openInputStream(uri)) {
                if (input == null) throw new IllegalArgumentException("Could not open the plugin file.");
                data = readLimited(input, MAX_FILE_BYTES);
            }
            manifest = new JSONObject(new String(data, StandardCharsets.UTF_8));
        }

        String name = manifest.optString("name", "").trim();
        if (name.isEmpty()) {
            JSONObject openai = manifest.optJSONObject("extensions");
            if (openai != null) {
                JSONObject extension = openai.optJSONObject("com.openai");
                JSONObject ui = extension == null ? null : extension.optJSONObject("interface");
                if (ui != null) name = ui.optString("displayName", "").trim();
            }
        }
        if (name.isEmpty()) throw new IllegalArgumentException("The plugin manifest has no name.");
        String version = manifest.optString("version", "unknown");
        StringBuilder instructions = new StringBuilder();
        instructions.append("Imported plugin: ").append(name).append(" (version ").append(version).append(").\n");
        String description = manifest.optString("description", "").trim();
        if (!description.isEmpty()) instructions.append(description).append("\n");
        JSONObject extensions = manifest.optJSONObject("extensions");
        JSONObject openai = extensions == null ? null : extensions.optJSONObject("com.openai");
        JSONObject ui = openai == null ? null : openai.optJSONObject("interface");
        if (ui != null) {
            String longDescription = ui.optString("longDescription", "").trim();
            if (!longDescription.isEmpty() && !longDescription.equals(description)) {
                instructions.append(longDescription).append("\n");
            }
        }
        int skillCount = skillTexts.size();
        for (String skill : skillTexts) {
            if (instructions.length() >= MAX_INSTRUCTIONS_CHARS) break;
            int remaining = MAX_INSTRUCTIONS_CHARS - instructions.length();
            instructions.append("\n").append(skill, 0, Math.min(skill.length(), remaining));
        }
        if (skillCount == 0) {
            instructions.append("\nOnly the manifest was imported. Import a ZIP containing plugin.json and skills/**/SKILL.md to load skill instructions.");
        }
        if (instructions.length() > MAX_INSTRUCTIONS_CHARS) {
            instructions.setLength(MAX_INSTRUCTIONS_CHARS);
        }
        return new ImportedPlugin(name, version, instructions.toString(), skillCount);
    }

    private static byte[] readLimited(InputStream input, int limit) throws Exception {
        ByteArrayOutputStream output = new ByteArrayOutputStream();
        byte[] buffer = new byte[8192];
        int read;
        while ((read = input.read(buffer)) != -1) {
            if (output.size() + read > limit) {
                throw new IllegalArgumentException("Plugin file is too large (2 MB maximum).");
            }
            output.write(buffer, 0, read);
        }
        return output.toByteArray();
    }

    private PluginPackageManager() {}
}
