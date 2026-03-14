const express = require('express');
const axios = require('axios');
const path = require('path');
const fs = require('fs');

const app = express();
const PORT = process.env.PORT || 3000;

// Middleware
app.use(express.json());
app.use(express.static('public'));

// Python Flask server URL (if running simultaneously)
const PYTHON_SERVER = 'http://localhost:5000';

// Routes
app.get('/', (req, res) => {
    res.sendFile(path.join(__dirname, 'public', 'index.html'));
});

// Proxy requests to Python server
app.post('/api/start-detection', async (req, res) => {
    try {
        const response = await axios.post(`${PYTHON_SERVER}/start_detection`);
        res.json(response.data);
    } catch (error) {
        res.status(500).json({ error: 'Failed to start detection' });
    }
});

app.post('/api/stop-detection', async (req, res) => {
    try {
        const response = await axios.post(`${PYTHON_SERVER}/stop_detection`);
        res.json(response.data);
    } catch (error) {
        res.status(500).json({ error: 'Failed to stop detection' });
    }
});

app.post('/api/calibrate', async (req, res) => {
    try {
        const response = await axios.post(`${PYTHON_SERVER}/calibrate`);
        res.json(response.data);
    } catch (error) {
        res.status(500).json({ error: 'Failed to calibrate' });
    }
});

app.get('/api/status', async (req, res) => {
    try {
        const response = await axios.get(`${PYTHON_SERVER}/get_status`);
        res.json(response.data);
    } catch (error) {
        res.status(500).json({ error: 'Failed to get status' });
    }
});

// Get motion captures
app.get('/api/captures', (req, res) => {
    const capturesDir = path.join(__dirname, 'motion_captures');
    
    if (!fs.existsSync(capturesDir)) {
        return res.json([]);
    }
    
    const files = fs.readdirSync(capturesDir)
        .filter(file => file.endsWith('.jpg'))
        .map(file => ({
            filename: file,
            path: `/motion_captures/${file}`,
            timestamp: file.replace('motion_', '').replace('.jpg', '')
        }))
        .sort((a, b) => b.timestamp.localeCompare(a.timestamp));
    
    res.json(files);
});

// Serve motion capture images
app.use('/motion_captures', express.static('motion_captures'));

// Start server
app.listen(PORT, () => {
    console.log(`🚀 Motion Detection Web Server running on http://localhost:${PORT}`);
    console.log('📱 Open the URL in your browser to access the web interface');
});

// Handle graceful shutdown
process.on('SIGINT', () => {
    console.log('\n🛑 Shutting down server...');
    process.exit(0);
});

module.exports = app;