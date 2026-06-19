const path = require('path');
const fs = require('fs');

/**
 * Sanitize a video title for safe use as a filename.
 * Keeps only alphanumeric, Khmer characters, and underscores; truncates to 100 chars.
 */
function sanitizeTitle(title) {
    if (!title || typeof title !== 'string') return '';
    return title.replace(/[^a-zA-Z0-9\u1780-\u17FF]/g, '_').substring(0, 100);
}

/**
 * Build a yt-dlp format option string based on the requested quality.
 * Returns the best available format when quality is 'best' or falsy.
 */
function buildFormatOption(quality) {
    if (!quality || quality === 'best') {
        return 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best';
    }
    return `bestvideo[height<=${quality}][ext=mp4]+bestaudio[ext=m4a]/best[height<=${quality}][ext=mp4]/best`;
}

/**
 * Validate the download request body.
 * Returns null if valid, or an error message string if invalid.
 */
function validateDownloadRequest(body) {
    if (!body) return 'Request body is missing';
    if (!body.url) return 'URL is required';
    if (!body.socketId) return 'Socket ID is required';
    return null;
}

/**
 * Ensure a directory exists, creating it recursively if needed.
 * Returns true if the directory exists (or was created), false on error.
 */
function ensureDirectory(dirPath) {
    try {
        if (!fs.existsSync(dirPath)) {
            fs.mkdirSync(dirPath, { recursive: true });
        }
        return true;
    } catch (err) {
        return false;
    }
}

/**
 * Resolve the full path for a download file and check whether it exists.
 * Returns { filePath, exists }.
 */
function resolveDownloadFile(downloadsDir, filename) {
    const filePath = path.join(downloadsDir, filename);
    const exists = fs.existsSync(filePath);
    return { filePath, exists };
}

module.exports = {
    sanitizeTitle,
    buildFormatOption,
    validateDownloadRequest,
    ensureDirectory,
    resolveDownloadFile,
};
