import 'package:flutter/material.dart';
import 'screens/home_screen.dart';

void main() => runApp(const SimplifierApp());

class SimplifierApp extends StatelessWidget {
  const SimplifierApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Text Simplifier',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        colorSchemeSeed: const Color(0xFF2F6F4E),
        useMaterial3: true,
      ),
      home: const HomeScreen(),
    );
  }
}
