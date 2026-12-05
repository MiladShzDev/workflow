import 'package:desktop/services/provider_response_images.dart';
import 'package:flutter_test/flutter_test.dart';

ProviderResponseImage image(String src, {int w = 300, int h = 200, String before = ''}) =>
    ProviderResponseImage(src: src, width: w, height: h, before: before);

void main() {
  test('parse keeps only safe HTTPS images with a usable rendered size', () {
    final parsed = ProviderResponseImages.parse(
      '[{"src":"https://cdn.example.com/a.png","width":320.4,"height":180,"before":"Intro"},'
      '{"src":"http://cdn.example.com/b.png","width":320,"height":180,"before":""},'
      '{"src":"https://user:pw@cdn.example.com/c.png","width":320,"height":180,"before":""},'
      '{"src":"https://cdn.example.com/d.png","width":10,"height":10,"before":""},'
      '{"src":"data:image/png;base64,AAAA","width":320,"height":180,"before":""}]',
    );
    expect(parsed, hasLength(1));
    expect(parsed.single.src, 'https://cdn.example.com/a.png');
    expect(parsed.single.width, 320);
    expect(parsed.single.height, 180);
  });

  test('parse tolerates malformed bridge output', () {
    expect(ProviderResponseImages.parse('not json'), isEmpty);
    expect(ProviderResponseImages.parse('{"a":1}'), isEmpty);
    expect(ProviderResponseImages.parse(null), isEmpty);
  });

  test('AsyncImage placeholders are replaced one-to-one in order', () {
    final result = ProviderResponseImages.embed(
      'One <AsyncImage query="x" aspectRatio="1:1"/> two <AsyncImage query="y"/> end',
      [
        image('https://cdn.example.com/1.png', w: 104, h: 104),
        image('https://cdn.example.com/2.png', w: 208, h: 120),
      ],
    );
    expect(result, contains('<img src="https://cdn.example.com/1.png" width="104" height="104">'));
    expect(result, contains('<img src="https://cdn.example.com/2.png" width="208" height="120">'));
    expect(result.indexOf('1.png'), lessThan(result.indexOf('2.png')));
    expect(result, isNot(contains('AsyncImage')));
  });

  test('images are placed after the text that preceded them', () {
    final result = ProviderResponseImages.embed(
      'First paragraph about cats.\n\nSecond paragraph about dogs.',
      [image('https://cdn.example.com/cat.png', before: 'First paragraph about cats.')],
    );
    expect(
      result.indexOf('cat.png'),
      inInclusiveRange(
        result.indexOf('cats.'),
        result.indexOf('Second paragraph'),
      ),
    );
  });

  test('unlocatable images are appended at the end', () {
    final result = ProviderResponseImages.embed(
      'Only text.',
      [image('https://cdn.example.com/x.png', before: 'text that is not present')],
    );
    expect(result.startsWith('Only text.'), isTrue);
    expect(result.trimRight().endsWith('height="200">'), isTrue);
  });

  test('image URLs are attribute-escaped', () {
    final result = ProviderResponseImages.embed(
      'Text',
      [image('https://cdn.example.com/a.png?x=1&y="2"')],
    );
    expect(result, contains('&amp;'));
    expect(result, isNot(contains('y="2"')));
  });
}
