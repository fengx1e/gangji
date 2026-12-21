package com.strengthvela.training;

import android.content.ContentProvider;
import android.content.ContentValues;
import android.content.Context;
import android.database.Cursor;
import android.database.MatrixCursor;
import android.net.Uri;
import android.os.ParcelFileDescriptor;
import android.provider.OpenableColumns;
import java.io.File;
import java.io.FileNotFoundException;
import java.util.ArrayList;

/** Only the reconstructed APK is available to an installer holding a temporary read grant. */
public final class UpdateProvider extends ContentProvider {
    private static final String NAME = "update.apk";

    static File file(Context context) { return new File(context.getCacheDir(), NAME); }

    static Uri uri(Context context) {
        return new Uri.Builder().scheme("content").authority(context.getPackageName() + ".updates")
                .appendPath(NAME).build();
    }

    @Override public boolean onCreate() { return true; }

    @Override public String getType(Uri requested) {
        return uri(getContext()).equals(requested) ? "application/vnd.android.package-archive" : null;
    }

    @Override public ParcelFileDescriptor openFile(Uri requested, String mode) throws FileNotFoundException {
        if (!"r".equals(mode) || getType(requested) == null) throw new FileNotFoundException();
        return ParcelFileDescriptor.open(file(getContext()), ParcelFileDescriptor.MODE_READ_ONLY);
    }

    @Override public Cursor query(Uri requested, String[] projection, String selection, String[] args, String order) {
        if (getType(requested) == null) return null;
        if (projection == null) projection = new String[]{OpenableColumns.DISPLAY_NAME, OpenableColumns.SIZE};
        ArrayList<String> columns = new ArrayList<>();
        ArrayList<Object> values = new ArrayList<>();
        for (String column : projection) {
            if (OpenableColumns.DISPLAY_NAME.equals(column)) values.add(NAME);
            else if (OpenableColumns.SIZE.equals(column)) values.add(file(getContext()).length());
            else continue;
            columns.add(column);
        }
        MatrixCursor result = new MatrixCursor(columns.toArray(new String[0]),1);
        result.addRow(values);
        return result;
    }

    @Override public Uri insert(Uri uri, ContentValues values) { throw new UnsupportedOperationException(); }
    @Override public int delete(Uri uri, String where, String[] args) { throw new UnsupportedOperationException(); }
    @Override public int update(Uri uri, ContentValues values, String where, String[] args) {
        throw new UnsupportedOperationException();
    }
}
