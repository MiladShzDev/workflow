import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:desktop/widgets/rich_response_renderer.dart';

void main() {
  testWidgets('renders Markdown and provider entity tags as rich content',
      (tester) async {
    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: SingleChildScrollView(
            child: RichResponseRenderer(
              content: '## ویژگی‌ها\n\nخودروی **Tesla Roadster** با فناوری برقی. '
                  '<Entity value="Tesla Roadster" category="vehicle" '
                  'disambig="electric car"/> <Cite refs={["source1"]}/>',
            ),
          ),
        ),
      ),
    );

    await tester.pumpAndSettle();

    expect(find.textContaining('ویژگی‌ها'), findsOneWidget);
    expect(find.textContaining('Tesla Roadster'), findsWidgets);
    expect(find.textContaining('<Entity'), findsNothing);
    expect(find.textContaining('<Cite'), findsNothing);
  });

  testWidgets('does not render scripts or unsafe javascript links',
      (tester) async {
    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: SingleChildScrollView(
            child: RichResponseRenderer(
              content: '<p>متن امن</p><script>alert("x")</script>'
                  '<a href="javascript:alert(1)">پیوند</a>',
            ),
          ),
        ),
      ),
    );

    await tester.pumpAndSettle();

    expect(find.textContaining('متن امن'), findsOneWidget);
    expect(find.textContaining('alert'), findsNothing);
    expect(find.textContaining('پیوند'), findsOneWidget);
  });

  testWidgets('does not expose AsyncImageGroup component syntax',
      (tester) async {
    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: SingleChildScrollView(
            child: RichResponseRenderer(
              content: '<AsyncImageGroup query={["Tesla Roadster 2026", '
                  '"Tesla Roadster interior"]} layout="bento"/>',
            ),
          ),
        ),
      ),
    );

    await tester.pumpAndSettle();

    expect(find.textContaining('AsyncImageGroup'), findsNothing);
    expect(find.textContaining('Tesla Roadster 2026'), findsOneWidget);
    expect(find.textContaining('Tesla Roadster interior'), findsOneWidget);
  });

  testWidgets('keeps plain responses selectable without rich parsing',
      (tester) async {
    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: RichResponseRenderer(content: 'سلام، این یک پاسخ ساده است.'),
        ),
      ),
    );

    expect(find.byType(SelectableText), findsOneWidget);
    expect(find.text('سلام، این یک پاسخ ساده است.'), findsOneWidget);
  });
}
