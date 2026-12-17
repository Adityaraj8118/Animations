# Sakura Growth Animation — Live Preview

This repository runs the Python Sakura animation as an autoplaying, looping video in a Streamlit web app.

## Run locally

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
streamlit run app.py
```

The app renders the animation on first launch and caches the generated MP4.

## Deploy on Streamlit Community Cloud

1. Push `app.py`, `sakura_animation.py`, and `requirements.txt` to a GitHub repository.
2. Open https://share.streamlit.io/ and sign in with GitHub.
3. Select **Create app**, choose the repository and branch.
4. Set **Main file path** to `app.py`.
5. Deploy.

The live page plays the animation muted, on loop. Browsers generally block autoplay with sound.
