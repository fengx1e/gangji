package com.strengthvela.training;

import android.content.ContentProvider;
import android.content.ContentValues;
import android.content.Context;
import android.database.Cursor;
import android.net.Uri;
import android.os.ParcelFileDescriptor;

import java.io.File;
import java.io.FileNotFoundException;

/**
 * The only files the system camera may write into: cache/camera/capture.jpg for a photo and capture.mp4 for a
 * video, granted per capture intent. Nothing else is reachable, and the file is moved into private storage
 * right after.
 */
public final class CameraProvider extends ContentProvider {
    static final String AUTHORITY = "com.strengthvela.training.camera";
    private static final String NAME = "capture.jpg";
    static final String VIDEO = "capture.mp4";

    static Uri uri() { return uri(NAME); }

    static Uri uri(String name) { return new Uri.Builder().scheme("content").authority(AUTHORITY).appendPath(name).build(); }

    static File file(Context context) { return file(context, NAME); }

    static File file(Context context, String name) { return new File(new File(context.getCacheDir(), "camera"), name); }

    @Override public boolean onCreate() { return true; }

    @Override public String getType(Uri uri) { return VIDEO.equals(uri.getLastPathSegment()) ? "video/mp4" : "image/jpeg"; }

    @Override public ParcelFileDescriptor openFile(Uri uri, String mode) throws FileNotFoundException {
        String name = uri.getLastPathSegment();
        if (!(NAME.equals(name) || VIDEO.equals(name)) || uri.getPathSegments().size() != 1) throw new FileNotFoundException();
        File file = file(getContext(), name);
        File parent = file.getParentFile();
        if (parent != null && !parent.isDirectory() && !parent.mkdirs()) throw new FileNotFoundException();
        return ParcelFileDescriptor.open(file, ParcelFileDescriptor.parseMode(mode));
    }

    @Override public Cursor query(Uri uri, String[] projection, String selection, String[] args, String order) { return null; }
    @Override public Uri insert(Uri uri, ContentValues values) { throw new UnsupportedOperationException(); }
    @Override public int delete(Uri uri, String selection, String[] args) { throw new UnsupportedOperationException(); }
    @Override public int update(Uri uri, ContentValues values, String selection, String[] args) { throw new UnsupportedOperationException(); }
}
