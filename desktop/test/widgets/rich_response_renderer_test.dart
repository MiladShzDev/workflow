import 'package:flutter/material.dart';
import 'package:flutter_html/flutter_html.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:desktop/widgets/rich_response_renderer.dart';

void main() {
  testWidgets('renders Markdown and provider entity tags as rich content',
      (tester) async {
    await tester.pumpWidget(
      MaterialApp(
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

  testWidgets('renders request-bound Provider presentation HTML with images in place', (tester) async {
    const presentationHtml = '''
<p>متن قبل از تصویر</p>
<p><img src="https://images.openai.com/example.jpg" alt="کیک شکلاتی" width="320" height="180"></p>
<p>متن بعد از تصویر</p>
''';
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: RichResponseRenderer(
            content: presentationHtml,
            preserveProviderContent: true,
          ),
        ),
      ),
    );
    await tester.pump();

    final rendered = tester.widget<Html>(find.byType(Html));
    final data = rendered.data ?? '';
    expect(data, contains('src="https://images.openai.com/example.jpg"'));
    expect(data, contains('width="320"'));
    expect(data, contains('height="180"'));
    expect(data.indexOf('متن قبل از تصویر'),
        lessThan(data.indexOf('https://images.openai.com/example.jpg')));
    expect(data.indexOf('https://images.openai.com/example.jpg'),
        lessThan(data.indexOf('متن بعد از تصویر')));
  });

  testWidgets('does not render scripts or unsafe javascript links',
      (tester) async {
    await tester.pumpWidget(
      MaterialApp(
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
      MaterialApp(
        home: Scaffold(
          body: SingleChildScrollView(
            child: RichResponseRenderer(
              content: '<AsyncImageGroup query={["Tesla Roadster 2026", '
                  '"Tesla Roadster interior"]} layout="bento"/>',
              imageQueryResolver: (_) async => null,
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
      MaterialApp(
        home: Scaffold(
          body: SingleChildScrollView(
            child: RichResponseRenderer(
              content: 'hůe ælaï mixing flour cocoa sugar\n'
                  '<box flex="1" gap={1}>\n'
                  '**آماده كردن مواد خشك ١٠**\n'
                  '.آرد، پودر كاكائو، شكر، بيكينكيودر و نمك را در يك كاسه مخلوط و الك كنيد\n'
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

  testWidgets('converts raw DIL ingredient checklist into readable Markdown',
      (tester) async {
    const response = r'''مواد لازم
{@body const ingredients = [{amount:"۲ پیمانه",name:"آرد سفید"},{amount:"۱ پیمانه",name:"شکر"},{amount:"۲ عدد",name:"تخم‌مرغ"}] }
{@body const [checked,setChecked] = DIL.useState([])}
{#each ingredients as item,i}
<checkbox checked={checked.includes(i)} onChange={v => setChecked(v)} />
{item.name} {item.amount}
{/each}
مواد آماده شده است.''';
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: RichResponseRenderer(content: response),
        ),
      ),
    );
    await tester.pumpAndSettle();
    final rendered = tester.widget<Html>(find.byType(Html));
    expect(rendered.data, contains('آرد سفید'));
    expect(rendered.data, contains('۲ پیمانه'));
    expect(rendered.data, contains('تخم‌مرغ'));
    expect(rendered.data, isNot(contains('{@body')));
    expect(rendered.data, isNot(contains('{#each')));
    expect(rendered.data, isNot(contains('DIL.useState')));
  });

  testWidgets('removes orphaned image aspect-ratio metadata', (tester) async {
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: RichResponseRenderer(
            content: '<AsyncImage query="round cake pan"/>\\n3:4, 112px',
            imageQueryResolver: (_) async => null,
          ),
        ),
      ),
    );
    await tester.pumpAndSettle();
    final rendered = tester.widget<Html>(find.byType(Html));
    expect(rendered.data, contains('round cake pan'));
    expect(rendered.data, isNot(contains('112px')));
  });

  testWidgets('renders GitHub Markdown tables and fenced code safely',
      (tester) async {
    const response = '''
| ویژگی | مقدار |
| --- | --- |
| زبان | فارسی |

```python
print("سلام")
```
''';
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: SingleChildScrollView(
            child: RichResponseRenderer(content: response),
          ),
        ),
      ),
    );
    await tester.pumpAndSettle();

    final rendered = tester.widget<Html>(find.byType(Html));
    expect(rendered.data, contains('<table>'));
    expect(rendered.data, contains('<th>ویژگی</th>'));
    // Fenced code is rendered by the selectable code-block widget, not Html's
    // <pre> tree, so the HTML payload contains only the Markdown table.
    expect(rendered.data, isNot(contains('<pre>')));
    expect(find.text('PYTHON'), findsOneWidget);
    expect(find.text('کپی'), findsOneWidget);
    expect(
      find.byWidgetPredicate(
        (widget) => widget is SelectableText && widget.data?.trim() == 'print("سلام")',
      ),
      findsOneWidget,
    );
    expect(rendered.style.containsKey('table'), isTrue);
    expect(find.byType(DataTable), findsOneWidget);
    expect(
      find.byWidgetPredicate(
        (widget) => widget is SingleChildScrollView &&
            widget.scrollDirection == Axis.horizontal,
      ),
      findsWidgets,
    );
    expect(rendered.style.containsKey('code'), isTrue);
  });



  testWidgets('renders fenced code as a selectable block with copy control',
      (tester) async {
    const response = 'متن توضیحی\n\n```python\nprint("سلام")\n```\n\nپایان پاسخ';
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: SingleChildScrollView(
            child: RichResponseRenderer(content: response),
          ),
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('PYTHON'), findsOneWidget);
    expect(find.text('کپی'), findsOneWidget);
    expect(find.byType(SelectableText), findsNWidgets(3));
    expect(
      find.byWidgetPredicate(
        (widget) => widget is SelectableText && widget.data?.trim() == 'print("سلام")',
      ),
      findsOneWidget,
    );
    expect(find.text('متن توضیحی'), findsOneWidget);
    expect(find.text('پایان پاسخ'), findsOneWidget);
  });


  testWidgets('renders file entities as metadata cards', (tester) async {
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: RichResponseRenderer(
            content: '<Entity value="report.pdf" category="file" '
                'disambig="PDF · 240 KB" url="https://example.com/report.pdf"/>',
          ),
        ),
      ),
    );
    await tester.pumpAndSettle();

    final rendered = tester.widget<Html>(find.byType(Html));
    expect(rendered.data, contains('<figure>'));
    expect(rendered.data, contains('report.pdf'));
    expect(rendered.data, contains('PDF · 240 KB'));
    expect(rendered.data, contains('https://example.com/report.pdf'));
    expect(rendered.style.containsKey('figure'), isTrue);
    expect(rendered.style.containsKey('figcaption'), isTrue);
  });

  testWidgets('uses a readable fallback for rejected image URLs',
      (tester) async {
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: RichResponseRenderer(
            content: '<img src="javascript:alert(1)" alt="تصویر آزمایشی">',
          ),
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('تصویر آزمایشی'), findsOneWidget);
    expect(find.byIcon(Icons.image_outlined), findsOneWidget);
  });

  testWidgets('keeps plain responses selectable without rich parsing',
      (tester) async {
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: RichResponseRenderer(content: 'سلام، این یک پاسخ ساده است.'),
        ),
      ),
    );

    expect(find.byType(SelectableText), findsOneWidget);
    expect(find.text('سلام، این یک پاسخ ساده است.'), findsOneWidget);
  });

  testWidgets('preserves provider-owned DIL-like text in CHAT display mode',
      (tester) async {
    const providerText = r'{"size":"1024x} {@body const x = 1}';
    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: RichResponseRenderer(
            content: providerText,
            preserveProviderContent: true,
          ),
        ),
      ),
    );

    final displayed = tester.widget<SelectableText>(find.byType(SelectableText));
    expect(displayed.data, providerText);
  });

  testWidgets('resolves AsyncImage query into a real image URL', (tester) async {
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: RichResponseRenderer(
            content: '<AsyncImage query="chocolate cake"/>',
            imageQueryResolver: (query) async {
              expect(query, 'chocolate cake');
              return 'https://upload.wikimedia.org/example.jpg';
            },
          ),
        ),
      ),
    );
    await tester.pumpAndSettle();
    final rendered = tester.widget<Html>(find.byType(Html));
    expect(rendered.data, contains('<img'));
    expect(rendered.data, contains('https://upload.wikimedia.org/example.jpg'));
    expect(rendered.data, isNot(contains('تصاویر مرتبط')));
  });


  testWidgets('renders every URL-backed provider image in its original order',
      (tester) async {
    const response = 'قبل تصویر اول '
        '<AsyncImage src="https://images.example.com/one.jpg" '
        'alt="اول" width={320} height={180}/> '
        'بین تصاویر '
        '![دوم](https://images.example.com/two.png) '
        '<img src="https://images.example.com/three.webp" '
        'alt="سوم" width="240"/> '
        '<AsyncImage src="https://images.example.com/four.gif" '
        'alt="چهارم"/> '
        '![پنجم](https://images.example.com/five.avif) بعد از تصاویر';
    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: SingleChildScrollView(
            child: RichResponseRenderer(
              content: response,
              preserveProviderContent: true,
            ),
          ),
        ),
      ),
    );

    final rendered = tester.widget<Html>(find.byType(Html));
    final renderedHtml = rendered.data ?? '';
    expect(renderedHtml.split('<img ').length - 1, 5);
    expect(renderedHtml, contains('https://images.example.com/one.jpg'));
    expect(renderedHtml, contains('https://images.example.com/two.png'));
    expect(renderedHtml, contains('https://images.example.com/three.webp'));
    expect(renderedHtml, contains('https://images.example.com/four.gif'));
    expect(renderedHtml, contains('https://images.example.com/five.avif'));
    expect(renderedHtml, contains('width="320"'));
    expect(renderedHtml, contains('height="180"'));
    expect(renderedHtml, contains('width="240"'));
    final renderedImages =
        tester.widgetList<Image>(find.byType(Image)).toList();
    expect(renderedImages, hasLength(5));
    expect(renderedImages[0].width, 320);
    expect(renderedImages[0].height, 180);
    expect(renderedImages[2].width, 240);
    expect(renderedHtml.indexOf('one.jpg'),
        lessThan(renderedHtml.indexOf('two.png')));
    expect(renderedHtml.indexOf('two.png'),
        lessThan(renderedHtml.indexOf('three.webp')));
    expect(renderedHtml.indexOf('three.webp'),
        lessThan(renderedHtml.indexOf('four.gif')));
    expect(renderedHtml.indexOf('four.gif'),
        lessThan(renderedHtml.indexOf('five.avif')));
    expect(renderedHtml, contains('قبل تصویر اول'));
    expect(renderedHtml, contains('بین تصاویر'));
    expect(renderedHtml, contains('بعد از تصاویر'));
  });


}
