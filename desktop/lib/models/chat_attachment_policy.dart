enum ChatAttachmentKind { image, text, unsupported }

/// Conservative local-chat attachment capability policy.
///
/// Selection is intentionally broader than execution: the picker accepts any
/// file, while this policy only admits formats with an implemented
/// extraction/inference path. GGUF image admission requires separate projector
/// metadata; the Backend still revalidates the runtime and projector at dispatch.
class ChatAttachmentPolicy {
  ChatAttachmentPolicy._();

  static const Set<String> textExtensions = {
    'txt',
    'md',
    'markdown',
    'json',
    'csv',
    'xml',
    'yaml',
    'yml',
    'html',
    'htm',
    'css',
    'js',
    'ts',
    'py',
    'dart',
    'java',
    'c',
    'h',
    'cpp',
    'hpp',
    'sh',
    'toml',
    'ini',
    'log',
    'sql',
    'mdx',
    'rst',
    'tex',
    'jsonl',
    'ndjson',
    'tsv',
    'properties',
    'conf',
    'cfg',
    'env',
    'go',
    'rs',
    'rb',
    'php',
    'swift',
    'kt',
    'kts',
    'cs',
    'scala',
    'lua',
    'r',
    'ipynb',
    'jsx',
    'tsx',
    'vue',
    'svelte',
    'graphql',
    'proto',
    'gradle',
    'bat',
    'ps1',
    'pl',
    'ex',
    'exs',
    'hs',
    'clj',
    'elm',
    'm',
    'mm',
    'vb',
    'fs',
    'fsx',
    'tf',
    'tfvars',
    'hcl',
    'nix',
    'diff',
    'patch',
    'po',
    'pot',
    'strings',
    'dockerignore',
    'gitignore',
    'editorconfig',
    'npmrc',
    'nvmrc',
    'prettierrc',
    'eslintrc',
    'babelrc',
    'gitattributes',
    'gitmodules',
    'gitconfig',
  };

  static const Set<String> textBasenames = {
    'dockerfile',
    'containerfile',
    'makefile',
    'gemfile',
    'rakefile',
    'procfile',
    'justfile',
    'brewfile',
    'readme',
    'license',
    'notice',
    'changelog',
    '.env.local',
    '.env.example',
    '.env.development',
    '.env.production',
  };

  static const Set<String> imageExtensions = {'jpg', 'jpeg', 'png', 'webp'};

  static String extensionOf(String filename) {
    final name = filename.trim();
    final dot = name.lastIndexOf('.');
    if (dot == 0 && name.length > 1) {
      return name.substring(1).toLowerCase();
    }
    if (dot < 0 || dot == name.length - 1) return '';
    return name.substring(dot + 1).toLowerCase();
  }

  static ChatAttachmentKind classify(String filename) {
    final basename = filename.trim().toLowerCase();
    if (textBasenames.contains(basename)) return ChatAttachmentKind.text;
    final extension = extensionOf(filename);
    if (textExtensions.contains(extension)) return ChatAttachmentKind.text;
    if (imageExtensions.contains(extension)) return ChatAttachmentKind.image;
    return ChatAttachmentKind.unsupported;
  }

  static String mediaTypeForTextExtension(String extension) =>
      switch (extension.toLowerCase()) {
        'txt' || 'ini' || 'log' => 'text/plain',
        'md' || 'markdown' => 'text/markdown',
        'json' => 'application/json',
        'csv' => 'text/csv',
        'tsv' => 'text/tab-separated-values',
        'jsonl' || 'ndjson' => 'application/x-ndjson',
        'ipynb' => 'application/json',
        'xml' => 'application/xml',
        'yaml' || 'yml' => 'application/yaml',
        'html' || 'htm' => 'text/html',
        'css' => 'text/css',
        'js' => 'text/javascript',
        'ts' => 'text/typescript',
        'py' => 'text/x-python',
        'dart' => 'text/x-dart',
        'java' => 'text/x-java',
        'c' || 'h' => 'text/x-c',
        'cpp' || 'hpp' => 'text/x-c++',
        'sh' => 'text/x-shellscript',
        'toml' => 'application/toml',
        'sql' => 'application/sql',
        _ => 'text/plain',
      };

  static bool isSupported({
    required String providerType,
    required String modelKind,
    required ChatAttachmentKind attachmentKind,
    required bool computerUseEnabled,
    bool visionCapable = false,
  }) {
    if (providerType != 'local') return false;
    if (computerUseEnabled) {
      return modelKind == 'ollama' && attachmentKind == ChatAttachmentKind.text;
    }
    if (modelKind == 'gguf' &&
        attachmentKind == ChatAttachmentKind.image &&
        !visionCapable) {
      return false;
    }
    return (modelKind == 'gguf' || modelKind == 'ollama') &&
        (attachmentKind == ChatAttachmentKind.text ||
            attachmentKind == ChatAttachmentKind.image);
  }
}
