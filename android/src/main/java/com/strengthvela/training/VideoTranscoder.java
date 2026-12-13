package com.strengthvela.training;

import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.SurfaceTexture;
import android.media.MediaCodec;
import android.media.MediaCodecInfo;
import android.media.MediaExtractor;
import android.media.MediaFormat;
import android.media.MediaMetadataRetriever;
import android.media.MediaMuxer;
import android.opengl.EGL14;
import android.opengl.EGLConfig;
import android.opengl.EGLContext;
import android.opengl.EGLDisplay;
import android.opengl.EGLExt;
import android.opengl.EGLSurface;
import android.opengl.GLES11Ext;
import android.opengl.GLES20;
import android.opengl.GLUtils;
import android.os.Handler;
import android.os.HandlerThread;
import android.view.Surface;

import java.io.File;
import java.io.IOException;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.FloatBuffer;

/**
 * Turns any video the phone can decode, or an animated GIF, into the one format custom exercise demos are kept in:
 * H.264 in MP4, cut to the centre square, at most {@link #FPS} frames a second, at most {@link #MAX_US} long, no
 * sound. The caller picks the side and bit rate: 720 px for the detail view like the catalog's own clips, 360 px for
 * the lists. Plays in every Android WebView.
 * Only framework codecs are used: the decoder draws into a SurfaceTexture, OpenGL scales and turns the frame
 * upright into the encoder's input surface, and MediaMuxer writes the file.
 */
final class VideoTranscoder {
    static final int FPS = 30;
    static final long MAX_US = 30_000_000L;
    private static final String AVC = MediaFormat.MIMETYPE_VIDEO_AVC;
    private static final long TIMEOUT_US = 10_000;
    /** A conversion that has not finished by then is given up (a stuck codec must not hang the save thread). */
    private static final long DEADLINE_MS = 180_000;

    private VideoTranscoder() {}

    /** Side of the square output for a picture shown at width × height: its short side, at most `edge`, in 8s. */
    static int side(int width, int height, int edge) {
        if (width <= 0 || height <= 0) throw new IllegalArgumentException("size");
        return Math.max(16, Math.min(edge, Math.min(width, height)) / 8 * 8);
    }

    /**
     * Texture coordinates for the quad's corners (bottom-left, bottom-right, top-left, top-right) that show the centre
     * square of a frame shown at width × height after turning it clockwise by `degrees`, as a video's rotation
     * metadata asks. Coordinates have their origin at the picture's bottom-left, as SurfaceTexture's transform gives
     * them; `flipped` is for bitmaps, which are uploaded top row first.
     */
    static float[] squareCorners(int degrees, int width, int height, boolean flipped) {
        float x0 = 0, x1 = 1, y0 = 0, y1 = 1;
        if (width > height) { x0 = (1f - (float) height / width) / 2; x1 = 1 - x0; }
        if (height > width) { y0 = (1f - (float) width / height) / 2; y1 = 1 - y0; }
        int turn = ((degrees % 360) + 360) % 360;
        float[] out = new float[8];
        float[][] corners = {{x0, y0}, {x1, y0}, {x0, y1}, {x1, y1}};
        for (int i = 0; i < 4; i++) {
            float x = corners[i][0], y = corners[i][1], s, t;
            switch (turn) {
                case 90 -> { s = 1 - y; t = x; }
                case 180 -> { s = 1 - x; t = 1 - y; }
                case 270 -> { s = y; t = 1 - x; }
                default -> { s = x; t = y; }
            }
            out[i * 2] = s;
            out[i * 2 + 1] = flipped ? 1 - t : t;
        }
        return out;
    }

    /** Whether a frame at `pts` is kept when the last kept one was at `last` (−1 for none): at most FPS a second. */
    static boolean keepFrame(long pts, long last) {
        return last < 0 || pts - last >= (1_000_000L / FPS) * 9 / 10;
    }

    // ---------------------------------------------------------------- video

    /** Converts a video file to a `edge`-square clip. Throws when the phone cannot decode it or no frame came out. */
    static void video(File input, File output, int edge, int bitRate) throws IOException {
        MediaExtractor extractor = new MediaExtractor();
        Encoder encoder = null;
        MediaCodec decoder = null;
        HandlerThread frames = null;
        Surface decoderSurface = null;
        SurfaceTexture texture = null;
        try {
            extractor.setDataSource(input.getAbsolutePath());
            int track = -1;
            MediaFormat format = null;
            for (int i = 0; i < extractor.getTrackCount(); i++) {
                MediaFormat candidate = extractor.getTrackFormat(i);
                String mime = candidate.getString(MediaFormat.KEY_MIME);
                if (mime != null && mime.startsWith("video/")) { track = i; format = candidate; break; }
            }
            if (format == null) throw new IOException("文件里没有视频画面");
            extractor.selectTrack(track);
            int width = format.getInteger(MediaFormat.KEY_WIDTH), height = format.getInteger(MediaFormat.KEY_HEIGHT);
            int rotation = rotation(input, format);
            // The renderer turns the frame itself; the decoder must not.
            format.setInteger(MediaFormat.KEY_ROTATION, 0);
            boolean turned = rotation % 180 != 0;
            int shownWidth = turned ? height : width, shownHeight = turned ? width : height;
            int side = side(shownWidth, shownHeight, edge);

            encoder = new Encoder(output, side, side, bitRate);
            Renderer renderer = encoder.renderer;
            frames = new HandlerThread("transcode-frames");
            frames.start();
            texture = new SurfaceTexture(renderer.externalTexture);
            FrameSignal signal = new FrameSignal();
            texture.setOnFrameAvailableListener(st -> signal.post(), new Handler(frames.getLooper()));
            decoderSurface = new Surface(texture);
            decoder = MediaCodec.createDecoderByType(format.getString(MediaFormat.KEY_MIME));
            decoder.configure(format, decoderSurface, null, 0);
            decoder.start();

            float[] corners = squareCorners(rotation, shownWidth, shownHeight, false), matrix = new float[16];
            MediaCodec.BufferInfo info = new MediaCodec.BufferInfo();
            long deadline = System.currentTimeMillis() + DEADLINE_MS, first = -1, last = -1;
            boolean inputDone = false, decoderDone = false;
            while (!decoderDone) {
                if (System.currentTimeMillis() > deadline) throw new IOException("转换超时");
                if (!inputDone) {
                    int index = decoder.dequeueInputBuffer(TIMEOUT_US);
                    if (index >= 0) {
                        ByteBuffer buffer = decoder.getInputBuffer(index);
                        int count = buffer == null ? -1 : extractor.readSampleData(buffer, 0);
                        long time = extractor.getSampleTime();
                        if (count < 0 || (first >= 0 && time - first > MAX_US + 1_000_000)) {
                            decoder.queueInputBuffer(index, 0, 0, 0, MediaCodec.BUFFER_FLAG_END_OF_STREAM);
                            inputDone = true;
                        } else {
                            decoder.queueInputBuffer(index, 0, count, time, 0);
                            extractor.advance();
                        }
                    }
                }
                encoder.drain(false);
                int out = decoder.dequeueOutputBuffer(info, TIMEOUT_US);
                if (out < 0) continue;
                boolean end = (info.flags & MediaCodec.BUFFER_FLAG_END_OF_STREAM) != 0;
                long pts = info.presentationTimeUs;
                if (info.size != 0 && first < 0) first = pts;
                long at = pts - Math.max(first, 0);
                boolean draw = info.size != 0 && at >= 0 && at <= MAX_US && keepFrame(at, last);
                decoder.releaseOutputBuffer(out, draw);
                if (draw) {
                    signal.await();
                    texture.updateTexImage();
                    texture.getTransformMatrix(matrix);
                    renderer.drawExternal(matrix, corners);
                    encoder.frame(at);
                    last = at;
                }
                if (end || (first >= 0 && at > MAX_US)) decoderDone = true;
            }
            if (last < 0) throw new IOException("没有读出画面");
            encoder.finish();
        } finally {
            if (decoder != null) try { decoder.stop(); } catch (RuntimeException ignored) { /* Already stopped. */ }
            if (decoder != null) decoder.release();
            if (decoderSurface != null) decoderSurface.release();
            if (texture != null) texture.release();
            if (frames != null) frames.quitSafely();
            if (encoder != null) encoder.release();
            extractor.release();
        }
    }

    /** Rotation metadata: the track format has it on most phones, the container on the rest. */
    private static int rotation(File input, MediaFormat format) {
        if (format.containsKey(MediaFormat.KEY_ROTATION)) return format.getInteger(MediaFormat.KEY_ROTATION);
        MediaMetadataRetriever retriever = new MediaMetadataRetriever();
        try {
            retriever.setDataSource(input.getAbsolutePath());
            String value = retriever.extractMetadata(MediaMetadataRetriever.METADATA_KEY_VIDEO_ROTATION);
            return value == null ? 0 : Integer.parseInt(value.trim());
        } catch (RuntimeException unknown) {
            return 0;
        } finally {
            try { retriever.release(); } catch (IOException | RuntimeException ignored) { /* Nothing to free. */ }
        }
    }

    // ---------------------------------------------------------------- GIF

    /**
     * Converts an animated GIF: one loop, sampled at FPS, on white (GIF transparency would turn black in video).
     * Returns false for a GIF with a single frame, which the caller keeps as a still picture instead.
     */
    @SuppressWarnings("deprecation")
    static boolean gif(File input, File output, int edge, int bitRate) throws IOException {
        android.graphics.Movie movie = android.graphics.Movie.decodeFile(input.getAbsolutePath());
        if (movie == null || movie.width() <= 0 || movie.height() <= 0) throw new IOException("不是可读的 GIF");
        long duration = Math.min(movie.duration(), MAX_US / 1000);
        if (duration <= 0) return false;
        Bitmap frame = Bitmap.createBitmap(movie.width(), movie.height(), Bitmap.Config.ARGB_8888);
        Canvas canvas = new Canvas(frame);
        int side = side(movie.width(), movie.height(), edge);
        float[] corners = squareCorners(0, movie.width(), movie.height(), true);
        Encoder encoder = new Encoder(output, side, side, bitRate);
        try {
            long deadline = System.currentTimeMillis() + DEADLINE_MS;
            long step = 1000L / FPS;
            for (long ms = 0; ms < duration; ms += step) {
                if (System.currentTimeMillis() > deadline) throw new IOException("转换超时");
                canvas.drawColor(Color.WHITE);
                movie.setTime((int) ms);
                movie.draw(canvas, 0, 0);
                encoder.renderer.drawBitmap(frame, corners);
                encoder.frame(ms * 1000);
                encoder.drain(false);
            }
            encoder.finish();
            return true;
        } finally {
            encoder.release();
            frame.recycle();
        }
    }

    // ---------------------------------------------------------------- encoder, EGL and drawing

    /** The H.264 encoder with an EGL window on its input surface, and the muxer it writes to. */
    private static final class Encoder {
        Renderer renderer;
        private final MediaCodec codec;
        private MediaMuxer muxer;
        private Surface surface;
        private EGLDisplay display;
        private EGLContext context;
        private EGLSurface window;
        private final MediaCodec.BufferInfo info = new MediaCodec.BufferInfo();
        private int track = -1;
        private boolean muxing;

        Encoder(File output, int width, int height, int bitRate) throws IOException {
            MediaFormat format = MediaFormat.createVideoFormat(AVC, width, height);
            format.setInteger(MediaFormat.KEY_COLOR_FORMAT, MediaCodecInfo.CodecCapabilities.COLOR_FormatSurface);
            format.setInteger(MediaFormat.KEY_BIT_RATE, bitRate);
            format.setInteger(MediaFormat.KEY_FRAME_RATE, FPS);
            format.setInteger(MediaFormat.KEY_I_FRAME_INTERVAL, 1);
            codec = MediaCodec.createEncoderByType(AVC);
            try {
                open(format, output, width, height);
            } catch (IOException | RuntimeException failed) {
                release();
                throw failed instanceof IOException io ? io : new IOException("这台手机的编码器不支持 " + width + "×" + height, failed);
            }
        }

        private void open(MediaFormat format, File output, int width, int height) throws IOException {
            codec.configure(format, null, null, MediaCodec.CONFIGURE_FLAG_ENCODE);
            surface = codec.createInputSurface();
            codec.start();
            muxer = new MediaMuxer(output.getAbsolutePath(), MediaMuxer.OutputFormat.MUXER_OUTPUT_MPEG_4);

            display = EGL14.eglGetDisplay(EGL14.EGL_DEFAULT_DISPLAY);
            int[] version = new int[2];
            if (!EGL14.eglInitialize(display, version, 0, version, 1)) throw new IOException("EGL 初始化失败");
            int[] attributes = {EGL14.EGL_RED_SIZE, 8, EGL14.EGL_GREEN_SIZE, 8, EGL14.EGL_BLUE_SIZE, 8, EGL14.EGL_ALPHA_SIZE, 8,
                    EGL14.EGL_RENDERABLE_TYPE, EGL14.EGL_OPENGL_ES2_BIT, EGLExt.EGL_RECORDABLE_ANDROID, 1, EGL14.EGL_NONE};
            EGLConfig[] configs = new EGLConfig[1];
            int[] found = new int[1];
            if (!EGL14.eglChooseConfig(display, attributes, 0, configs, 0, 1, found, 0) || found[0] == 0) {
                throw new IOException("没有可录制的 EGL 配置");
            }
            context = EGL14.eglCreateContext(display, configs[0], EGL14.EGL_NO_CONTEXT,
                    new int[]{EGL14.EGL_CONTEXT_CLIENT_VERSION, 2, EGL14.EGL_NONE}, 0);
            window = EGL14.eglCreateWindowSurface(display, configs[0], surface, new int[]{EGL14.EGL_NONE}, 0);
            if (context == null || context == EGL14.EGL_NO_CONTEXT || window == null || window == EGL14.EGL_NO_SURFACE
                    || !EGL14.eglMakeCurrent(display, window, window, context)) {
                throw new IOException("EGL 窗口创建失败");
            }
            GLES20.glViewport(0, 0, width, height);
            renderer = new Renderer();
        }

        /** Sends what was just drawn as the frame at `timeUs`. */
        void frame(long timeUs) {
            EGLExt.eglPresentationTimeANDROID(display, window, timeUs * 1000);
            EGL14.eglSwapBuffers(display, window);
        }

        void finish() throws IOException {
            codec.signalEndOfInputStream();
            drain(true);
            if (!muxing) throw new IOException("编码器没有输出");
        }

        /** Moves the encoded frames to the muxer; with `toEnd`, until the end of the stream. */
        void drain(boolean toEnd) throws IOException {
            long deadline = System.currentTimeMillis() + 10_000;
            while (true) {
                int index = codec.dequeueOutputBuffer(info, toEnd ? TIMEOUT_US : 0);
                if (index == MediaCodec.INFO_TRY_AGAIN_LATER) {
                    if (!toEnd) return;
                    if (System.currentTimeMillis() > deadline) throw new IOException("编码器没有结束");
                } else if (index == MediaCodec.INFO_OUTPUT_FORMAT_CHANGED) {
                    if (muxing) throw new IOException("编码格式变了两次");
                    track = muxer.addTrack(codec.getOutputFormat());
                    muxer.setOrientationHint(0);
                    muxer.start();
                    muxing = true;
                } else if (index >= 0) {
                    ByteBuffer data = codec.getOutputBuffer(index);
                    boolean config = (info.flags & MediaCodec.BUFFER_FLAG_CODEC_CONFIG) != 0;
                    if (data != null && info.size > 0 && !config && muxing) {
                        data.position(info.offset);
                        data.limit(info.offset + info.size);
                        muxer.writeSampleData(track, data, info);
                    }
                    codec.releaseOutputBuffer(index, false);
                    if ((info.flags & MediaCodec.BUFFER_FLAG_END_OF_STREAM) != 0) return;
                }
            }
        }

        void release() {
            try { codec.stop(); } catch (RuntimeException ignored) { /* Never started or already stopped. */ }
            codec.release();
            if (muxer != null) {
                try { if (muxing) muxer.stop(); } catch (RuntimeException ignored) { /* An unfinished file is discarded. */ }
                muxer.release();
            }
            if (display != null && display != EGL14.EGL_NO_DISPLAY) {
                EGL14.eglMakeCurrent(display, EGL14.EGL_NO_SURFACE, EGL14.EGL_NO_SURFACE, EGL14.EGL_NO_CONTEXT);
                if (window != null) EGL14.eglDestroySurface(display, window);
                if (context != null) EGL14.eglDestroyContext(display, context);
                EGL14.eglReleaseThread();
                EGL14.eglTerminate(display);
            }
            if (surface != null) surface.release();
        }
    }

    /** Waits for the decoder's frame to reach the SurfaceTexture (its callback runs on another thread). */
    private static final class FrameSignal {
        private boolean ready;

        synchronized void post() { ready = true; notifyAll(); }

        synchronized void await() throws IOException {
            long until = System.currentTimeMillis() + 2_500;
            while (!ready) {
                long left = until - System.currentTimeMillis();
                if (left <= 0) throw new IOException("等待画面超时");
                try { wait(left); } catch (InterruptedException e) { Thread.currentThread().interrupt(); throw new IOException("已取消"); }
            }
            ready = false;
        }
    }

    /** Draws a full-frame quad from the decoder's external texture or from a bitmap. */
    private static final class Renderer {
        private static final String VERTEX =
                "attribute vec4 aPosition;\nattribute vec4 aTexCoord;\nuniform mat4 uTexMatrix;\nvarying vec2 vTexCoord;\n"
                + "void main() { gl_Position = aPosition; vTexCoord = (uTexMatrix * aTexCoord).xy; }\n";
        private static final String EXTERNAL =
                "#extension GL_OES_EGL_image_external : require\nprecision mediump float;\nvarying vec2 vTexCoord;\n"
                + "uniform samplerExternalOES sTexture;\nvoid main() { gl_FragColor = texture2D(sTexture, vTexCoord); }\n";
        private static final String PLAIN =
                "precision mediump float;\nvarying vec2 vTexCoord;\nuniform sampler2D sTexture;\n"
                + "void main() { gl_FragColor = texture2D(sTexture, vTexCoord); }\n";
        private static final float[] QUAD = {-1, -1, 1, -1, -1, 1, 1, 1};
        private static final float[] IDENTITY = new float[16];
        static { android.opengl.Matrix.setIdentityM(IDENTITY, 0); }

        final int externalTexture;
        private final int externalProgram, plainProgram, plainTexture;
        private final FloatBuffer quad = floats(QUAD);

        Renderer() throws IOException {
            externalProgram = program(EXTERNAL);
            plainProgram = program(PLAIN);
            int[] names = new int[2];
            GLES20.glGenTextures(2, names, 0);
            externalTexture = names[0];
            plainTexture = names[1];
            GLES20.glBindTexture(GLES11Ext.GL_TEXTURE_EXTERNAL_OES, externalTexture);
            parameters(GLES11Ext.GL_TEXTURE_EXTERNAL_OES);
            GLES20.glBindTexture(GLES20.GL_TEXTURE_2D, plainTexture);
            parameters(GLES20.GL_TEXTURE_2D);
        }

        void drawExternal(float[] texMatrix, float[] corners) {
            draw(externalProgram, GLES11Ext.GL_TEXTURE_EXTERNAL_OES, externalTexture, texMatrix, corners);
        }

        void drawBitmap(Bitmap bitmap, float[] corners) {
            GLES20.glBindTexture(GLES20.GL_TEXTURE_2D, plainTexture);
            GLUtils.texImage2D(GLES20.GL_TEXTURE_2D, 0, bitmap, 0);
            draw(plainProgram, GLES20.GL_TEXTURE_2D, plainTexture, IDENTITY, corners);
        }

        private void draw(int program, int target, int texture, float[] texMatrix, float[] corners) {
            GLES20.glClearColor(1, 1, 1, 1);
            GLES20.glClear(GLES20.GL_COLOR_BUFFER_BIT);
            GLES20.glUseProgram(program);
            GLES20.glActiveTexture(GLES20.GL_TEXTURE0);
            GLES20.glBindTexture(target, texture);
            GLES20.glUniform1i(GLES20.glGetUniformLocation(program, "sTexture"), 0);
            GLES20.glUniformMatrix4fv(GLES20.glGetUniformLocation(program, "uTexMatrix"), 1, false, texMatrix, 0);
            int position = GLES20.glGetAttribLocation(program, "aPosition");
            int coord = GLES20.glGetAttribLocation(program, "aTexCoord");
            quad.position(0);
            GLES20.glEnableVertexAttribArray(position);
            GLES20.glVertexAttribPointer(position, 2, GLES20.GL_FLOAT, false, 0, quad);
            FloatBuffer texCoords = floats(corners);
            GLES20.glEnableVertexAttribArray(coord);
            GLES20.glVertexAttribPointer(coord, 2, GLES20.GL_FLOAT, false, 0, texCoords);
            GLES20.glDrawArrays(GLES20.GL_TRIANGLE_STRIP, 0, 4);
            GLES20.glDisableVertexAttribArray(position);
            GLES20.glDisableVertexAttribArray(coord);
        }

        private static void parameters(int target) {
            GLES20.glTexParameteri(target, GLES20.GL_TEXTURE_MIN_FILTER, GLES20.GL_LINEAR);
            GLES20.glTexParameteri(target, GLES20.GL_TEXTURE_MAG_FILTER, GLES20.GL_LINEAR);
            GLES20.glTexParameteri(target, GLES20.GL_TEXTURE_WRAP_S, GLES20.GL_CLAMP_TO_EDGE);
            GLES20.glTexParameteri(target, GLES20.GL_TEXTURE_WRAP_T, GLES20.GL_CLAMP_TO_EDGE);
        }

        private static int program(String fragment) throws IOException {
            int program = GLES20.glCreateProgram();
            GLES20.glAttachShader(program, shader(GLES20.GL_VERTEX_SHADER, VERTEX));
            GLES20.glAttachShader(program, shader(GLES20.GL_FRAGMENT_SHADER, fragment));
            GLES20.glLinkProgram(program);
            int[] linked = new int[1];
            GLES20.glGetProgramiv(program, GLES20.GL_LINK_STATUS, linked, 0);
            if (linked[0] != GLES20.GL_TRUE) throw new IOException("着色器链接失败：" + GLES20.glGetProgramInfoLog(program));
            return program;
        }

        private static int shader(int type, String source) throws IOException {
            int shader = GLES20.glCreateShader(type);
            GLES20.glShaderSource(shader, source);
            GLES20.glCompileShader(shader);
            int[] compiled = new int[1];
            GLES20.glGetShaderiv(shader, GLES20.GL_COMPILE_STATUS, compiled, 0);
            if (compiled[0] == 0) throw new IOException("着色器编译失败：" + GLES20.glGetShaderInfoLog(shader));
            return shader;
        }

        private static FloatBuffer floats(float[] values) {
            FloatBuffer buffer = ByteBuffer.allocateDirect(values.length * 4).order(ByteOrder.nativeOrder()).asFloatBuffer();
            buffer.put(values).position(0);
            return buffer;
        }
    }
}
