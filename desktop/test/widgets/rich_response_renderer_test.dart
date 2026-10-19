import 'package:flutter/material.dart';
import 'package:flutter_html/flutter_html.dart';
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

    final rendered = tester.widget<Html>(find.byType(Html));
    expect(rendered.data, contains('ویژگی‌ها'));
    expect(rendered.data, contains('Tesla Roadster'));
    expect(rendered.data, isNot(contains('<Entity')));
    expect(rendered.data, isNot(contains('<Cite')));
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

    final rendered = tester.widget<Html>(find.byType(Html));
    expect(rendered.data, contains('متن امن'));
    expect(rendered.data, isNot(contains('alert')));
    expect(rendered.data, contains('پیوند'));
    expect(rendered.data, isNot(contains('javascript:')));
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

    final rendered = tester.widget<Html>(find.byType(Html));
    expect(rendered.data, isNot(contains('AsyncImageGroup')));
    expect(rendered.data, contains('Tesla Roadster 2026'));
    expect(rendered.data, contains('Tesla Roadster interior'));
  });

  testWidgets('normalizes DIL layout wrappers and renders their Markdown',
      (tester) async {
    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: SingleChildScrollView(
            child: RichResponseRenderer(
              content: 'hůe ælaï mixing flour cocoa sugar\\n'
                  '<box flex="1" gap={1}>\\n'
                  '**آماده كردن مواد خشك ١٠**\\n'
                  '.آرد، پودر كاكائو، شكر، بيكينكيودر و نمك را در يك كاسه مخلوط و الك كنيد\\n'
                  '</box>',
            ),
          ),
        ),
      ),
    );

    await tester.pumpAndSettle();

    final rendered = tester.widget<Html>(find.byType(Html));
    expect(rendered.data, isNot(contains('<box')));
    expect(rendered.data, isNot(contains('</box>')));
    expect(rendered.data, contains('<strong>آماده كردن مواد خشك ١٠</strong>'));
    expect(rendered.data, contains('آرد، پودر كاكائو'));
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
