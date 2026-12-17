# Sakura — Real-time 3D Website

This is a full-screen WebGL/Three.js animation, not an embedded video. It runs in the browser and loops continuously.

## Deploy on GitHub Pages

1. Replace the old repository contents with the files in this folder.
2. Keep `index.html` at the repository root.
3. In GitHub, open **Settings → Pages**.
4. Set **Deploy from a branch**, branch `main`, folder `/ (root)`, then Save.
5. Wait for the Pages deployment and open `https://adityaraj8118.github.io/Animations/`.

No Python, Streamlit, MP4, or build step is required. Three.js is loaded from jsDelivr CDN, so visitors need an internet connection.

## Frame rate note

The animation uses `renderer.setAnimationLoop()` and does not hard-cap the frame rate. Actual displayed FPS depends on the device GPU, browser, and monitor refresh rate. A 90/120 Hz display is needed to see 90/120 distinct frames per second.
