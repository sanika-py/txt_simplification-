# Trilingual Text Simplifier (English · Hindi · Marathi)

Scan a page or paste text, and get a simpler version. Built to pair with OCR and Flutter.

```
Flutter app ──photo──► OCR ──text──► FastAPI ──► language detect ──► simplifier ──► simple text
              (ML Kit on-device)      (or server Tesseract)             (mT5 model | rule fallback)
```

## Tech stack
| Layer | Choice | Why |
|---|---|---|
| Mobile | Flutter + `image_picker` | one codebase for Android and iOS |
| OCR (phone) | Google ML Kit (Latin + Devanagari) | offline, fast, private |
| OCR (server) | Tesseract `eng+hin+mar` | fallback, and good for batch scans |
| API | FastAPI | typed, async, auto docs at `/docs` |
| Model | mT5-small, fine-tuned (`simplify <lang>: ...`) | one model for all 3 languages |
| Fallback | Rule engine (word swaps + sentence splitting) | works with zero training |
| Metrics | SARI + BLEU | SARI is the standard score for simplification |

## Quick start (no training needed)
```bash
pip install -r requirements.txt
cd backend && uvicorn app.main:app --reload      # http://localhost:8000/docs
pytest ../tests
```
Without a trained model the API uses the rule engine (`"engine": "rules"`).

## Train the model
```bash
# 1. Build data (English real + Hindi/Marathi synthetic via NLLB + your hand-written pairs)
python training/prepare_data.py --out data/train.jsonl --extra data/sample/seed.jsonl
# 2. Fine-tune (GPU strongly recommended; use --bf16 on Ampere or newer)
python training/train.py --data data/train.jsonl --out models/simplifier-mt5
# 3. Evaluate on a held-out file with the same format
python training/evaluate.py --model models/simplifier-mt5 --data data/test.jsonl
# 4. Serve with the model
MODEL_DIR=models/simplifier-mt5 uvicorn app.main:app --app-dir backend
```

## Important: data quality
Hindi and Marathi simplification datasets are scarce. The synthetic pairs from translation
help, but they can sound unnatural. Quality improves most when you add **hand-written
pairs** (`data/sample/seed.jsonl` shows the format; the 10 included rows are only for
smoke-testing). Aim for 500+ per language, reviewed by a native speaker.

## API
- `POST /simplify` `{"text": "...", "lang": "hi"}` (`lang` optional, auto-detected)
- `POST /ocr-simplify` multipart field `image` (server OCR then simplify)
- `GET /health`

## Flutter
See `flutter_app/ANDROID_IOS_SETUP.md`.

## Docker
```bash
docker build -t simplifier .
docker run -p 8000:8000 -v $PWD/models:/models -e MODEL_DIR=/models/simplifier-mt5 simplifier
```

## Ideas for later
- Export the model to ONNX/TFLite for fully on-device simplification.
- Add a "simplicity level" prefix (easy / medium) during training.
- Add text-to-speech in the app for low-literacy users.
