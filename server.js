const express = require('express');
const cors = require('cors');
const helmet = require('helmet');
const rateLimit = require('express-rate-limit');
const youtubedl = require('youtube-dl-exec');
const path = require('path');
const fs = require('fs');
const http = require('http');
const { Server } = require("socket.io");

const app = express();
const server = http.createServer(app);
const io = new Server(server);
const PORT = process.env.PORT || 3000;

// Security headers
app.use(helmet({
    contentSecurityPolicy: false, // Disabled due to inline styles/scripts in index.html
    crossOriginEmbedderPolicy: false,
}));

// CORS — restrict to known origins (adjust for production domain)
const ALLOWED_ORIGINS = process.env.ALLOWED_ORIGINS
    ? process.env.ALLOWED_ORIGINS.split(',')
    : ['http://localhost:3000'];

app.use(cors({
    origin: ALLOWED_ORIGINS,
    methods: ['GET', 'POST'],
}));

// Rate limiting — prevent abuse of download endpoint
const downloadLimiter = rateLimit({
    windowMs: 60 * 1000, // 1 minute
    max: 10, // max 10 download requests per minute per IP
    message: { error: 'Too many requests. Please try again later.' },
});

app.use(express.json({ limit: '1kb' }));
app.use(express.static('public'));
app.use('/DATE', express.static(path.join(__dirname, 'DATE')));

// ថតសម្រាប់រក្សាទុកវីដេអូ
const downloadsDir = path.join(__dirname, 'downloads');
if (!fs.existsSync(downloadsDir)) {
    fs.mkdirSync(downloadsDir, { recursive: true });
}

// គ្រប់គ្រងការភ្ជាប់ពី Client
io.on('connection', (socket) => {
  console.log('A user connected:', socket.id);
  socket.on('disconnect', () => {
    console.log('User disconnected:', socket.id);
  });
});

// Allowed URL patterns for video platforms (prevent SSRF)
const ALLOWED_URL_PATTERNS = [
    /^https?:\/\/(www\.)?(youtube\.com|youtu\.be)\//,
    /^https?:\/\/(www\.|vm\.)?tiktok\.com\//,
    /^https?:\/\/(www\.)?instagram\.com\//,
    /^https?:\/\/(www\.)?(facebook\.com|fb\.watch)\//,
    /^https?:\/\/(www\.)?(twitter\.com|x\.com)\//,
    /^https?:\/\/(www\.)?pinterest\.com\//,
    /^https?:\/\/(www\.)?reddit\.com\//,
    /^https?:\/\/(www\.)?dailymotion\.com\//,
    /^https?:\/\/(www\.)?vimeo\.com\//,
];

const ALLOWED_QUALITIES = ['best', '2160', '1440', '1080', '720', '480', '360'];

function isValidUrl(url) {
    return ALLOWED_URL_PATTERNS.some(pattern => pattern.test(url));
}

// Route ទាញយកវីដេអូ
app.post('/download', downloadLimiter, (req, res) => {
    const { url, quality, socketId } = req.body;

    if (!url || !socketId) {
        return res.status(400).json({ error: 'សូមបញ្ចូល URL និង Socket ID' });
    }

    // Validate URL against allowlist to prevent SSRF
    if (!isValidUrl(url)) {
        return res.status(400).json({ error: 'URL is not from a supported video platform.' });
    }

    // Validate quality parameter
    if (quality && !ALLOWED_QUALITIES.includes(quality)) {
        return res.status(400).json({ error: 'Invalid quality option.' });
    }

    // ឆ្លើយតបទៅ Client ភ្លាមៗថាដំណើរការបានចាប់ផ្តើម
    res.status(200).json({ message: "Download process initiated." });

    // ដំណើរការទាញយកនៅ Background
    (async () => {
        try {
            const info = await youtubedl(url, { dumpSingleJson: true, noWarnings: true, preferFreeFormats: true });
            const safeTitle = info.title.replace(/[^a-zA-Z0-9ក-៩]/g, '_').substring(0, 100);
            const outputPath = path.join(downloadsDir, `${safeTitle}.%(ext)s`);

            let formatOption = 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best';
            if (quality && quality !== 'best') {
                formatOption = `bestvideo[height<=${quality}][ext=mp4]+bestaudio[ext=m4a]/best[height<=${quality}][ext=mp4]/best`;
            }

            const ytdlProcess = youtubedl.exec(url, {
                output: outputPath,
                format: formatOption,
                mergeOutputFormat: 'mp4',
                noWarnings: true,
                restrictFilenames: true,
                concurrentFragments: 10,
                forceIpv4: true
            });

            // តាមដាន Output ដើម្បីចាប់យកភាគរយ
            ytdlProcess.stdout.on('data', (data) => {
                const output = data.toString();
                const progressMatch = output.match(/\[download\]\s+([0-9\.]+)%/);
                if (progressMatch && progressMatch[1]) {
                    const percentage = parseFloat(progressMatch[1]);
                    io.to(socketId).emit('downloadProgress', { progress: percentage });
                }
            });

            // នៅពេលដំណើរការចប់
            ytdlProcess.on('close', (code) => {
                if (code === 0) { // បើជោគជ័យ
                    const finalFileName = `${safeTitle}.mp4`;
                    io.to(socketId).emit('downloadComplete', {
                        success: true,
                        title: info.title,
                        thumbnail: info.thumbnail || '',
                        downloadUrl: `/download-file/${encodeURIComponent(finalFileName)}`,
                    });
                } else {
                    io.to(socketId).emit('downloadError', { error: 'ការទាញយកបានបរាជ័យ។' });
                }
            });

        } catch (error) {
            console.error(error);
            io.to(socketId).emit('downloadError', { error: 'មិនអាចទាញយកបានទេ។ សូមពិនិត្យ URL ម្តងទៀត។' });
        }
    })();
});

// Serve ឯកសារសម្រាប់ download (with path traversal protection)
app.get('/download-file/:filename', (req, res) => {
    const filename = path.basename(req.params.filename); // Strip any directory components
    const file = path.join(downloadsDir, filename);

    // Ensure resolved path is still within downloadsDir (defense in depth)
    if (!file.startsWith(downloadsDir + path.sep)) {
        return res.status(400).send('Invalid filename');
    }

    if (fs.existsSync(file)) {
        res.download(file);
    } else {
        res.status(404).send('File not found');
    }
});

server.listen(PORT, () => {
    console.log(`🚀 Server ដំណើរការនៅ http://localhost:${PORT}`);
});