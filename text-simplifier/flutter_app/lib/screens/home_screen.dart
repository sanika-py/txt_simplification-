import 'dart:io';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:image_picker/image_picker.dart';
import '../api_service.dart';
import '../ocr_service.dart';

class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key});
  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  final _controller = TextEditingController();
  final _api = ApiService();
  final _ocr = OcrService();
  final _picker = ImagePicker();

  bool _busy = false;
  bool _onDeviceOcr = true;
  String? _lang; // null = auto-detect
  SimplifyResult? _result;

  static const _langs = {null: 'Auto', 'en': 'English', 'hi': 'हिन्दी', 'mr': 'मराठी'};

  Future<void> _run(Future<void> Function() job) async {
    setState(() => _busy = true);
    try {
      await job();
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context)
            .showSnackBar(SnackBar(content: Text(e.toString().replaceFirst('Exception: ', ''))));
      }
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _simplifyText() => _run(() async {
        final text = _controller.text.trim();
        if (text.isEmpty) throw Exception('Type or scan some text first.');
        final r = await _api.simplify(text, lang: _lang);
        setState(() => _result = r);
      });

  Future<void> _scan(ImageSource source) async {
    final picked = await _picker.pickImage(source: source, imageQuality: 90);
    if (picked == null) return;
    final file = File(picked.path);
    await _run(() async {
      if (_onDeviceOcr) {
        final text = await _ocr.read(file);
        if (text.isEmpty) throw Exception('No text found in the image.');
        _controller.text = text; // let the user fix OCR mistakes before simplifying
        final r = await _api.simplify(text, lang: _lang);
        setState(() => _result = r);
      } else {
        final r = await _api.ocrSimplify(file);
        _controller.text = r.original;
        setState(() => _result = r);
      }
    });
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final r = _result;
    return Scaffold(
      appBar: AppBar(title: const Text('Text Simplifier')),
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            Wrap(
              spacing: 8,
              children: [
                for (final e in _langs.entries)
                  ChoiceChip(
                    label: Text(e.value),
                    selected: _lang == e.key,
                    onSelected: (_) => setState(() => _lang = e.key),
                  ),
              ],
            ),
            const SizedBox(height: 12),
            TextField(
              controller: _controller,
              minLines: 5,
              maxLines: 10,
              decoration: const InputDecoration(
                border: OutlineInputBorder(),
                hintText: 'Paste text here or scan a page…',
              ),
            ),
            const SizedBox(height: 8),
            SwitchListTile(
              contentPadding: EdgeInsets.zero,
              title: const Text('On-device OCR'),
              subtitle: Text(_onDeviceOcr
                  ? 'Photo stays on your phone'
                  : 'Photo is sent to the server (Tesseract)'),
              value: _onDeviceOcr,
              onChanged: (v) => setState(() => _onDeviceOcr = v),
            ),
            Row(
              children: [
                Expanded(
                  child: OutlinedButton.icon(
                    onPressed: _busy ? null : () => _scan(ImageSource.camera),
                    icon: const Icon(Icons.photo_camera),
                    label: const Text('Camera'),
                  ),
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: OutlinedButton.icon(
                    onPressed: _busy ? null : () => _scan(ImageSource.gallery),
                    icon: const Icon(Icons.photo_library),
                    label: const Text('Gallery'),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 8),
            FilledButton.icon(
              onPressed: _busy ? null : _simplifyText,
              icon: _busy
                  ? const SizedBox(
                      width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
                  : const Icon(Icons.auto_fix_high),
              label: const Text('Simplify'),
            ),
            if (r != null) ...[
              const SizedBox(height: 20),
              Card(
                child: Padding(
                  padding: const EdgeInsets.all(16),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        children: [
                          Chip(label: Text(_langs[r.language] ?? r.language)),
                          const SizedBox(width: 8),
                          Text('${r.before} → ${r.after} words/sentence',
                              style: Theme.of(context).textTheme.bodySmall),
                          const Spacer(),
                          IconButton(
                            tooltip: 'Copy',
                            icon: const Icon(Icons.copy),
                            onPressed: () => Clipboard.setData(ClipboardData(text: r.simplified)),
                          ),
                        ],
                      ),
                      SelectableText(r.simplified,
                          style: Theme.of(context).textTheme.bodyLarge?.copyWith(height: 1.5)),
                      const SizedBox(height: 8),
                      Text('Engine: ${r.engine}', style: Theme.of(context).textTheme.labelSmall),
                    ],
                  ),
                ),
              ),
            ],
          ],
        ),
      ),
    );
  }
}
