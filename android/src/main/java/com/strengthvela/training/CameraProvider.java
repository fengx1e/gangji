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
 * The one file the system camera may write a progress photo into: cache/camera/capture.jpg, granted per
 * capture intent. Nothing else is reachable, and the file is moved into private storage right after.
 */
public final class CameraProvider extends ContentProvider {
    static final String AUTHORITY = "com.strengthvela.training.camera";
    private static final String NAME = "capture.jpg";

    static Uri uri() { return new Uri.Builder().scheme("content").authority(AUTHORITY).appendPath(NAME).build(); }

    static File file(Context context) { return new File(new File(context.getCacheDir(), "camera"), NAME); }

    @Override public boolean onCreate() { return true; }

    @Override public String getType(Uri uri) { return "image/jpeg"; }

    @Override public ParcelFileDescriptor openFile(Uri uri, String mode) throws FileNotFoundException {
        if (!NAME.equals(uri.getLastPathSegment()) || uri.getPathSegments().size() != 1) throw new FileNotFoundException();
        File file = file(getContext());
        File parent = file.getParentFile();
        if (parent != null && !parent.isDirectory() && !parent.mkdirs()) throw new FileNotFoundException();
        return ParcelFileDescriptor.open(file, ParcelFileDescriptor.parseMode(mode));
    }

    @Override public Cursor query(Uri uri, String[] projection, String selection, String[] args, String order) { return null; }
    @Override public Uri insert(Uri uri, ContentValues values) { throw new UnsupportedOperationException(); }
    @Override public int delete(Uri uri, String selection, String[] args) { throw new UnsupportedOperationException(); }
    @Override public int update(Uri uri, ContentValues values, String selection, String[] args) { throw new UnsupportedOperationException(); }
}
