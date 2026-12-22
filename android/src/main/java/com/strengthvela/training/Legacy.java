package com.strengthvela.training;

/**
 * Names from before the project was renamed from 杠迹 (gangji) to 来硬的 (laiyingde), in the phone's native code.
 *
 * This is the only Java file that still spells them. Every value here is read, never written for new data:
 * backups, share codes, WebDAV snapshots and keys made by older versions must keep working after an update.
 * The phone pages keep their own list in assets/legacy.js.
 */
final class Legacy {
    private Legacy() {}

    /** Backup files exported by 0.6.2 and earlier. */
    static final String BACKUP_FORMAT = "gangji-backup";
    /** Sync paths of a Sites plugin deployed before the rename; tried when the new path answers 404. */
    static final String SYNC_PREFIX = "/gangji/v1/";
    /** Snapshot time header that an old Sites plugin requires. Sent beside the new header while old plugins exist. */
    static final String EXPORT_HEADER = "X-Gangji-Exported-At";
    /** Android Keystore keys that encrypt saved sync and WebDAV credentials. Moved to the new alias on first use. */
    static final String CLOUD_KEY_ALIAS = "gangji-cloud-sync";
    static final String DAV_KEY_ALIAS = "gangji-dav";
    /** WebDAV snapshot names and header uploaded before the rename, still restorable. */
    static final String DAV_FILE = "gangji-[0-9]+-[a-f0-9]{8}[.]gjv";
    static final int VAULT_MAGIC = 0x474a5631; // "GJV1"
    /** Plan share codes that older versions copy, still importable. */
    static final String PLAN_MARK = "GANGJI-PLAN-";
    /**
     * Health Connect deduplicates a workout by its client record id. Sessions keep this prefix so that a workout
     * exported before the update is updated in place rather than added a second time.
     */
    static final String HEALTH_RECORD_PREFIX = "gangji-";
    /** The repository's name before the rename. GitHub's API answers 301 there, so it is only a fallback. */
    static final String REPOSITORY = "fengx1e/gangji";
}
