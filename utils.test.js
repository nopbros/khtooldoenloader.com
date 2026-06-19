const path = require('path');
const fs = require('fs');
const os = require('os');
const {
    sanitizeTitle,
    buildFormatOption,
    validateDownloadRequest,
    ensureDirectory,
    resolveDownloadFile,
} = require('./utils');

// ---------------------------------------------------------------------------
// sanitizeTitle
// ---------------------------------------------------------------------------
describe('sanitizeTitle', () => {
    test('keeps alphanumeric characters', () => {
        expect(sanitizeTitle('Hello123')).toBe('Hello123');
    });

    test('replaces special characters with underscores', () => {
        expect(sanitizeTitle('My Video! @#$')).toBe('My_Video_____');
    });

    test('replaces spaces and punctuation with underscores', () => {
        const result = sanitizeTitle('Hello World - Episode 1');
        expect(result).not.toContain(' ');
        expect(result).not.toContain('-');
    });

    test('preserves Khmer Unicode characters', () => {
        const khmer = '\u1780\u1781\u1782'; // Khmer letters
        const result = sanitizeTitle(khmer);
        expect(result).toContain('\u1780');
    });

    test('truncates to 100 characters', () => {
        const longTitle = 'A'.repeat(200);
        expect(sanitizeTitle(longTitle)).toHaveLength(100);
    });

    test('returns empty string for null/undefined/empty input', () => {
        expect(sanitizeTitle(null)).toBe('');
        expect(sanitizeTitle(undefined)).toBe('');
        expect(sanitizeTitle('')).toBe('');
    });

    test('returns empty string for non-string input', () => {
        expect(sanitizeTitle(42)).toBe('');
        expect(sanitizeTitle({})).toBe('');
    });
});

// ---------------------------------------------------------------------------
// buildFormatOption
// ---------------------------------------------------------------------------
describe('buildFormatOption', () => {
    const bestDefault = 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best';

    test('returns best format when quality is null', () => {
        expect(buildFormatOption(null)).toBe(bestDefault);
    });

    test('returns best format when quality is undefined', () => {
        expect(buildFormatOption(undefined)).toBe(bestDefault);
    });

    test('returns best format when quality is "best"', () => {
        expect(buildFormatOption('best')).toBe(bestDefault);
    });

    test('returns height-constrained format for 720', () => {
        const result = buildFormatOption('720');
        expect(result).toContain('height<=720');
    });

    test('returns height-constrained format for 480', () => {
        const result = buildFormatOption('480');
        expect(result).toContain('height<=480');
    });

    test('returns height-constrained format for 1080', () => {
        const result = buildFormatOption('1080');
        expect(result).toContain('height<=1080');
        expect(result).toContain('ext=mp4');
    });
});

// ---------------------------------------------------------------------------
// validateDownloadRequest
// ---------------------------------------------------------------------------
describe('validateDownloadRequest', () => {
    test('returns null for a valid body', () => {
        expect(validateDownloadRequest({ url: 'https://example.com', socketId: 'abc' })).toBeNull();
    });

    test('returns error when body is null', () => {
        expect(validateDownloadRequest(null)).toBeTruthy();
    });

    test('returns error when body is undefined', () => {
        expect(validateDownloadRequest(undefined)).toBeTruthy();
    });

    test('returns error when url is missing', () => {
        expect(validateDownloadRequest({ socketId: 'abc' })).toBeTruthy();
    });

    test('returns error when socketId is missing', () => {
        expect(validateDownloadRequest({ url: 'https://example.com' })).toBeTruthy();
    });

    test('returns error when url is empty string', () => {
        expect(validateDownloadRequest({ url: '', socketId: 'abc' })).toBeTruthy();
    });
});

// ---------------------------------------------------------------------------
// ensureDirectory
// ---------------------------------------------------------------------------
describe('ensureDirectory', () => {
    let tmpDir;

    beforeEach(() => {
        tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'utils-test-'));
    });

    afterEach(() => {
        fs.rmSync(tmpDir, { recursive: true, force: true });
    });

    test('returns true for an existing directory', () => {
        expect(ensureDirectory(tmpDir)).toBe(true);
    });

    test('creates a new directory and returns true', () => {
        const newDir = path.join(tmpDir, 'sub', 'deep');
        expect(ensureDirectory(newDir)).toBe(true);
        expect(fs.existsSync(newDir)).toBe(true);
    });

    test('returns true when called twice on the same path', () => {
        const newDir = path.join(tmpDir, 'double');
        expect(ensureDirectory(newDir)).toBe(true);
        expect(ensureDirectory(newDir)).toBe(true);
    });
});

// ---------------------------------------------------------------------------
// resolveDownloadFile
// ---------------------------------------------------------------------------
describe('resolveDownloadFile', () => {
    let tmpDir;

    beforeEach(() => {
        tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'resolve-test-'));
    });

    afterEach(() => {
        fs.rmSync(tmpDir, { recursive: true, force: true });
    });

    test('returns exists=false for a file that does not exist', () => {
        const { filePath, exists } = resolveDownloadFile(tmpDir, 'nope.mp4');
        expect(exists).toBe(false);
        expect(filePath).toBe(path.join(tmpDir, 'nope.mp4'));
    });

    test('returns exists=true for a file that exists', () => {
        const name = 'video.mp4';
        fs.writeFileSync(path.join(tmpDir, name), 'data');
        const { filePath, exists } = resolveDownloadFile(tmpDir, name);
        expect(exists).toBe(true);
        expect(filePath).toBe(path.join(tmpDir, name));
    });
});
