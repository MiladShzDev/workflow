import 'package:desktop/services/provider_response_images.dart';
import 'package:flutter_test/flutter_test.dart';

const asset1 = 'ans_AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA';
const asset2 = 'ans_BBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB';
const asset3 = 'ans_CCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCC';

ProviderResponseImage image(
  String src, {
  int w = 300,
  int h = 200,
  String before = '',
  String? asset = asset1,
}) =>
    ProviderResponseImage(
      src: src,
      width: w,
      height: h,
      before: before,
      assetId: asset,
    );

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
        image('https://cdn.example.com/1.png', w: 104, h: 104, asset: asset1),
        image('https://cdn.example.com/2.png', w: 208, h: 120, asset: asset2),
      ],
    );
    expect(result, contains('[MYAGENT_ANSWER_IMAGE:$asset1:104:104]'));
    expect(result, contains('[MYAGENT_ANSWER_IMAGE:$asset2:208:120]'));
    expect(result.indexOf(asset1), lessThan(result.indexOf(asset2)));
    expect(result, isNot(contains('AsyncImage')));
  });

  test('provider URLs never appear in the embedded response', () {
    final result = ProviderResponseImages.embed(
      'Text <AsyncImage query="x"/>',
      [image('https://cdn.example.com/secret.png?token=abc')],
    );
    expect(result, isNot(contains('cdn.example.com')));
    expect(result, isNot(contains('token=abc')));
    expect(result, isNot(contains('<img')));
  });

  test('a failed download is dropped but keeps later placeholders aligned', () {
    final result = ProviderResponseImages.embed(
      'A <AsyncImage query="x"/> B <AsyncImage query="y"/>',
      [
        image('https://cdn.example.com/1.png', asset: null),
        image('https://cdn.example.com/2.png', asset: asset2),
      ],
    );
    expect(result, isNot(contains(asset1)));
    expect(result.indexOf('B'), lessThan(result.indexOf(asset2)));
    expect(result.indexOf('A'), lessThan(result.indexOf('B')));
  });

  test('images are placed after the text that preceded them', () {
    final result = ProviderResponseImages.embed(
      'First paragraph about cats.\n\nSecond paragraph about dogs.',
      [image('https://cdn.example.com/cat.png', before: 'First paragraph about cats.')],
    );
    expect(
      result.indexOf(asset1),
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
    expect(result.trimRight().endsWith('$asset1:300:200]'), isTrue);
  });

  test('direct download rejects private and local hosts', () {
    for (final host in const [
      'localhost', '127.0.0.1', '10.1.2.3', '192.168.0.5', '172.16.0.1',
      '172.31.255.1', '169.254.169.254', '::1', 'printer.local', 'fd00::1',
    ]) {
      expect(ProviderResponseImages.isPrivateOrLocalHost(host), isTrue, reason: host);
    }
    for (final host in const ['images.openai.com', '8.8.8.8', '172.32.0.1']) {
      expect(ProviderResponseImages.isPrivateOrLocalHost(host), isFalse, reason: host);
    }
  });

  test('direct download refuses non-HTTPS and private URLs without a request', () async {
    expect(await ProviderResponseImages.downloadDirect('http://images.openai.com/a.png'), isNull);
    expect(await ProviderResponseImages.downloadDirect('https://127.0.0.1/a.png'), isNull);
    expect(await ProviderResponseImages.downloadDirect('https://localhost/a.png'), isNull);
  });

  test('parse accepts the scan envelope with diagnostics', () {
    final parsed = ProviderResponseImages.parse(
      '{"images":[{"src":"https://images.openai.com/a?purpose=inline","width":112,"height":112,"before":"x"}],'
      '"diag":{"node":true,"total":8,"not_https":0,"hidden_or_small":7}}',
    );
    expect(parsed, hasLength(1));
    expect(parsed.single.width, 112);
  });

  test('markdown links to a rendered image URL become local images in place', () {
    const src = 'https://images.openai.com/static-rsc-4/abc?purpose=inline';
    final result = ProviderResponseImages.embed(
      '# Cake\n\n[Cake photo | Site]($src)\n\n[site.com](https://site.com/page)\n\nStep 1',
      [image(src, w: 640, h: 360)],
    );
    expect(result, isNot(contains('images.openai.com')));
    expect(result, contains('https://site.com/page'));
    expect(
      result.indexOf('[MYAGENT_ANSWER_IMAGE:$asset1:640:360]'),
      inInclusiveRange(result.indexOf('# Cake'), result.indexOf('site.com')),
    );
  });

  test('ChatGPT row/box layout is flattened around replaced placeholders', () {
    final result = ProviderResponseImages.embed(
      '## Steps\n\n<row align=start gap={3}>\n'
      '  <AsyncImage query="mixing eggs" aspectRatio="1:1" maxWidth="112px"/>\n'
      '  <box flex="1" gap={1}>\n'
      '    **Step 1**\n\n'
      '    Mix the eggs.\n'
      '  </box>\n</row>\n<divider color="subtle"/>\n<row align=start gap={3}>\n'
      '  <AsyncImage query="milk"/>\n  <box flex="1">\n    **Step 2**\n  </box>\n</row>',
      [
        image('https://images.openai.com/1', w: 112, h: 112, asset: asset1),
        image('https://images.openai.com/2', w: 112, h: 112, asset: asset2),
      ],
    );
    expect(result, isNot(contains('<row')));
    expect(result, isNot(contains('<box')));
    expect(result, isNot(contains('<divider')));
    expect(result, contains('\n**Step 1**'));
    expect(result, contains('\nMix the eggs.'));
    expect(result.indexOf(asset1), lessThan(result.indexOf('**Step 1**')));
    expect(result.indexOf('**Step 1**'), lessThan(result.indexOf(asset2)));
    expect(result.indexOf(asset2), lessThan(result.indexOf('**Step 2**')));
  });

  test('layout flattening leaves fenced code and top-level indentation alone', () {
    const text = '- item\n    - nested\n```\n  <row>\n    code\n```';
    expect(ProviderResponseImages.flattenProviderLayout(text), text);
  });

  test('AsyncImageGroup consumes one image per query', () {
    final result = ProviderResponseImages.embed(
      '# Cake\n\n<AsyncImageGroup query={["a cake","a slice","shavings"]} aspectRatio="5:4" layout="bento"/>\n\n'
      'Steps\n\n<AsyncImage query="ganache" aspectRatio="16:9" width="100%"/>\n\nEnd',
      [
        image('https://images.openai.com/1', asset: asset1),
        image('https://images.openai.com/2', asset: null),
        image('https://images.openai.com/3', asset: asset2),
        image('https://images.openai.com/4', asset: asset3),
      ],
    );
    expect(result, isNot(contains('AsyncImage')));
    expect(result.indexOf(asset1), lessThan(result.indexOf('Steps')));
    expect(result.indexOf(asset2), lessThan(result.indexOf('Steps')));
    expect(result.indexOf(asset3), greaterThan(result.indexOf('Steps')));
    expect(result.indexOf(asset3), lessThan(result.indexOf('End')));
  });

  test('unresolved placeholders and layout tags are cleaned from the answer', () {
    final result = ProviderResponseImages.cleanProviderMarkup(
      '# Cake\n\n<AsyncImage query="x"/>\n\n<box gap={3}>\n  <row align=start>\n'
      '    <AsyncImage query="y"/>\n    <box flex="1">\n      **Step**\n\n      Mix.\n'
      '    </box>\n  </row>\n</box>\n\n<badge color="success">Tip</badge>\n\nEnd',
    );
    expect(result, isNot(contains('<')));
    expect(result, contains('\n**Step**'));
    expect(result, contains('\nMix.'));
    expect(result, contains('**Tip**'));
    expect(ProviderResponseImages.cleanProviderMarkup('plain  text'), 'plain  text');
  });
}
