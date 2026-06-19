const express = require('express');
const cors = require('cors');
const youtubedl = require('youtube-dl-exec');
const path = require('path');
const fs = require('fs');
const { exec } = require('child_process'); // For opening folder
const http = require('http');
const { Server } = require("socket.io");

const app = express();
const server = http.createServer(app);
const io = new Server(server);
const PORT = process.env.PORT || 3000;

app.use(cors());
app.use(express.json());
app.use(express.static('public'));
app.use('/DATE', express.static(path.join(__dirname, 'DATE')));

// ថតសម្រាប់រក្សាទុកវីដេអូ
const downloadsDir = path.join(__dirname, 'downloads');
try {
    if (!fs.existsSync(downloadsDir)) {
        fs.mkdirSync(downloadsDir, { recursive: true });
    }
} catch (err) {
    console.error('Failed to create downloads directory:', err.message);
    process.exit(1);
}

// គ្រប់គ្រងការភ្ជាប់ពី Client
io.on('connection', (socket) => {
  console.log('A user connected:', socket.id);
  socket.on('disconnect', () => {
    console.log('User disconnected:', socket.id);
  });
});

// Route ទាញយកវីដេអូ
app.post('/download', (req, res) => {
    const { url, quality, socketId } = req.body;

    if (!url || !socketId) {
        return res.status(400).json({ error: 'សូមបញ្ចូល URL និង Socket ID' });
    }

    // ឆ្លើយតបទៅ Client ភ្លាមៗថាដំណើរការបានចាប់ផ្តើម
    res.status(200).json({ message: "Download process initiated." });

    // ដំណើរការទាញយកនៅ Background
    (async () => {
        try {
            const info = await youtubedl(url, { dumpSingleJson: true, noWarnings: true, preferFreeFormats: true });
            if (!info || !info.title) {
                io.to(socketId).emit('downloadError', { error: 'មិនអាចទាញយកព័ត៌មានវីដេអូបានទេ។ សូមពិនិត្យ URL ម្តងទៀត។' });
                return;
            }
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

            // តាមដាន stderr សម្រាប់កំហុស
            let stderrOutput = '';
            if (ytdlProcess.stderr) {
                ytdlProcess.stderr.on('data', (data) => {
                    stderrOutput += data.toString();
                });
            }

            // តាមដាន Output ដើម្បីចាប់យកភាគរយ
            if (ytdlProcess.stdout) {
                ytdlProcess.stdout.on('data', (data) => {
                    const output = data.toString();
                    const progressMatch = output.match(/\[download\]\s+([0-9\.]+)%/);
                    if (progressMatch && progressMatch[1]) {
                        const percentage = parseFloat(progressMatch[1]);
                        io.to(socketId).emit('downloadProgress', { progress: percentage });
                    }
                });
            }

            // ដោះស្រាយកំហុសពេល process មិនអាចចាប់ផ្តើមបាន
            ytdlProcess.on('error', (err) => {
                console.error('Failed to start download process:', err.message);
                io.to(socketId).emit('downloadError', { error: 'មិនអាចចាប់ផ្តើមដំណើរការទាញយកបានទេ។ សូមពិនិត្យថា yt-dlp ត្រូវបានដំឡើង។' });
            });

            // នៅពេលដំណើរការចប់
            ytdlProcess.on('close', (code) => {
                if (code === 0) { // បើជោគជ័យ
                    const finalFileName = `${safeTitle}.mp4`;
                    io.to(socketId).emit('downloadComplete', {
                        success: true,
                        title: info.title,
                        thumbnail: info.thumbnail || '',
                        downloadUrl: `/download-file/${finalFileName}`,
                    });
                    if (process.platform === 'win32') {
                        exec(`explorer.exe "${downloadsDir}"`, (err) => {
                            if (err) console.error('Failed to open downloads folder:', err.message);
                        });
                    }
                } else {
                    const errorDetail = stderrOutput.trim().split('\n').pop() || 'ការទាញយកបានបរាជ័យ។';
                    console.error(`Download failed with code ${code}:`, stderrOutput);
                    io.to(socketId).emit('downloadError', { error: `ការទាញយកបានបរាជ័យ។ (${errorDetail})` });
                }
            });

        } catch (error) {
            console.error(error);
            io.to(socketId).emit('downloadError', { error: 'មិនអាចទាញយកបានទេ។ សូមពិនិត្យ URL ម្តងទៀត។' });
        }
    })();
});

// Serve ឯកសារសម្រាប់ download
app.get('/download-file/:filename', (req, res) => {
    const filename = req.params.filename;
    const file = path.join(downloadsDir, filename);

    // ការពារ path traversal attack
    if (!file.startsWith(downloadsDir + path.sep) && file !== downloadsDir) {
        return res.status(400).send('Invalid filename');
    }

    if (fs.existsSync(file)) {
        res.download(file, (err) => {
            if (err && !res.headersSent) {
                console.error('File download error:', err.message);
                res.status(500).send('Error downloading file');
            }
        });
    } else {
        res.status(404).send('File not found');
    }
});

server.listen(PORT, () => {
    console.log(`🚀 Server ដំណើរការនៅ http://localhost:${PORT}`);
}).on('error', (err) => {
    if (err.code === 'EADDRINUSE') {
        console.error(`Port ${PORT} is already in use. Please use a different port.`);
    } else {
        console.error('Server failed to start:', err.message);
    }
    process.exit(1);
});