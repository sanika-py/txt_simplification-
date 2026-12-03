import 'dart:convert';
import 'dart:io';
import 'package:http/http.dart' as http;

class SimplifyResult {
  final String language;
  final String original;
  final String simplified;
  final String engine;
  final double before;
  final double after;

  SimplifyResult.fromJson(Map<String, dynamic> j)
      : language = j['language'],
        original = j['original'],
        simplified = j['simplified'],
        engine = j['engine'],
        before = (j['readability']['words_per_sentence_before'] as num).toDouble(),
        after = (j['readability']['words_per_sentence_after'] as num).toDouble();
}

class ApiService {
  /// Android emulator -> 10.0.2.2 reaches your computer's localhost.
  /// Real phone -> use your computer's LAN IP or a deployed HTTPS URL.
  static const String baseUrl =
      String.fromEnvironment('API_URL', defaultValue: 'http://10.0.2.2:8000');

  static const _timeout = Duration(seconds: 60);

  Future<SimplifyResult> simplify(String text, {String? lang}) async {
    final res = await http
        .post(
          Uri.parse('$baseUrl/simplify'),
          headers: {'Content-Type': 'application/json; charset=utf-8'},
          body: jsonEncode({'text': text, if (lang != null) 'lang': lang}),
        )
        .timeout(_timeout);
    return _parse(res.statusCode, res.bodyBytes);
  }

  /// Sends the photo to the server, which runs Tesseract and then simplifies.
  Future<SimplifyResult> ocrSimplify(File image) async {
    final req = http.MultipartRequest('POST', Uri.parse('$baseUrl/ocr-simplify'))
      ..files.add(await http.MultipartFile.fromPath('image', image.path));
    final streamed = await req.send().timeout(_timeout);
    final res = await http.Response.fromStream(streamed);
    return _parse(res.statusCode, res.bodyBytes);
  }

  SimplifyResult _parse(int code, List<int> bytes) {
    final body = utf8.decode(bytes); // decode as UTF-8 so Devanagari is safe
    if (code != 200) {
      throw Exception('Server error $code: $body');
    }
    return SimplifyResult.fromJson(jsonDecode(body));
  }
}
