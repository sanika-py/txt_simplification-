import 'dart:io';
import 'package:google_mlkit_text_recognition/google_mlkit_text_recognition.dart';

/// On-device OCR (works offline, no image leaves the phone).
/// ML Kit has separate recognizers for Latin and Devanagari scripts, so we
/// run both and keep the result with more characters. The package spells
/// the enum "devanagiri" - that is not a typo here.
class OcrService {
  Future<String> read(File file) async {
    final input = InputImage.fromFile(file);
    final latin = TextRecognizer(script: TextRecognitionScript.latin);
    final deva = TextRecognizer(script: TextRecognitionScript.devanagiri);
    try {
      final results = await Future.wait([
        latin.processImage(input),
        deva.processImage(input),
      ]);
      final a = results[0].text.trim();
      final b = results[1].text.trim();
      final best = b.length > a.length ? b : a;
      return best.replaceAll(RegExp(r'\s+'), ' ');
    } finally {
      await latin.close();
      await deva.close();
    }
  }
}
