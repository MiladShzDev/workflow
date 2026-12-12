import 'package:flutter/material.dart';

import '../design_system/myagent_tokens.dart';

enum ChatModelTask { text, vision }

class ChatModelRouter {
  ChatModelRouter._();

  static List<Map<String, dynamic>> candidates({
    required List<Map<String, dynamic>> providers,
    required Map<String, String> selectedProviderByTask,
    required ChatModelTask task,
  }) {
    final specialty = ChatModelSpecialty.all.firstWhere(
      (item) => item.id == task.name,
    );
    final selectedId = selectedProviderByTask[task.name];
    if (selectedId == null) return const [];
    return providers.where((provider) {
      if (provider['id']?.toString() != selectedId ||
          provider['enabled'] != true ||
          !ChatModelSpecialty.canSelect(provider, specialty)) {
        return false;
      }
      if (task == ChatModelTask.vision) {
        if (provider['provider_type'] != 'local') return false;
        final configuration = provider['configuration'];
        final modelKind = configuration is Map
            ? configuration['model_kind']?.toString() ?? 'ollama'
            : 'ollama';
        if (modelKind != 'gguf' && modelKind != 'ollama') return false;
        if (modelKind == 'gguf') {
          final modelPath = configuration is Map
              ? configuration['model_path']?.toString().trim()
              : null;
          final projector = configuration is Map
              ? configuration['mmproj_path']?.toString().trim()
              : null;
          if (modelPath == null ||
              modelPath.isEmpty ||
              projector == null ||
              projector.isEmpty) {
            return false;
          }
        } else {
          final modelId = configuration is Map
              ? configuration['model_id']?.toString().trim()
              : null;
          if (modelId == null || modelId.isEmpty) return false;
        }
      }
      return true;
    }).toList(growable: false);
  }
}

class ChatModelSpecialty {
  const ChatModelSpecialty({
    required this.id,
    required this.label,
    required this.capabilityIds,
    required this.color,
    required this.icon,
    required this.executableInChat,
    required this.unavailableReason,
  });

  final String id;
  final String label;
  final Set<String> capabilityIds;
  final Color color;
  final IconData icon;
  final bool executableInChat;
  final String unavailableReason;

  static const all = <ChatModelSpecialty>[
    ChatModelSpecialty(
      id: 'text',
      label: 'Text & conversation',
      capabilityIds: {'chat', 'text-generation'},
      color: Color(0xFF35D6E8),
      icon: Icons.chat_bubble_outline_rounded,
      executableInChat: true,
      unavailableReason: '',
    ),
    ChatModelSpecialty(
      id: 'coding',
      label: 'Coding',
      capabilityIds: {'code-generation', 'code-execution'},
      color: Color(0xFFA78BFA),
      icon: Icons.code_rounded,
      executableInChat: false,
      unavailableReason: 'Coding has no separate task-routing control yet; assign a model under Text & conversation for ordinary text dispatch.',
    ),
    ChatModelSpecialty(
      id: 'vision',
      label: 'Image understanding',
      capabilityIds: {'vision', 'image-input'},
      color: Color(0xFF60A5FA),
      icon: Icons.visibility_outlined,
      executableInChat: true,
      unavailableReason: '',
    ),
    ChatModelSpecialty(
      id: 'image',
      label: 'Image generation & editing',
      capabilityIds: {'image-generation'},
      color: Color(0xFFF472B6),
      icon: Icons.image_outlined,
      executableInChat: true,
      unavailableReason: '',
    ),
    ChatModelSpecialty(
      id: 'stt',
      label: 'Speech to text',
      capabilityIds: {'voice-input'},
      color: Color(0xFF4ADE80),
      icon: Icons.mic_none_rounded,
      executableInChat: false,
      unavailableReason: 'Speech recognition is not connected to ordinary Chat yet.',
    ),
    ChatModelSpecialty(
      id: 'tts',
      label: 'Text to speech & audio output',
      capabilityIds: {'voice-output'},
      color: Color(0xFFFB923C),
      icon: Icons.volume_up_outlined,
      executableInChat: false,
      unavailableReason: 'Speech synthesis is not connected to ordinary Chat yet.',
    ),
    ChatModelSpecialty(
      id: 'audio-analysis',
      label: 'Audio analysis',
      capabilityIds: {'audio-analysis'},
      color: Color(0xFFFBBF24),
      icon: Icons.graphic_eq_rounded,
      executableInChat: false,
      unavailableReason: 'No typed audio-analysis adapter is available yet.',
    ),
    ChatModelSpecialty(
      id: 'video',
      label: 'Video generation',
      capabilityIds: {'video-generation'},
      color: Color(0xFFFB7185),
      icon: Icons.movie_creation_outlined,
      executableInChat: true,
      unavailableReason: '',
    ),
    ChatModelSpecialty(
      id: 'video-understanding',
      label: 'Video understanding',
      capabilityIds: {'video-understanding'},
      color: Color(0xFFE879F9),
      icon: Icons.video_library_outlined,
      executableInChat: false,
      unavailableReason: 'No typed video-understanding adapter is available yet.',
    ),
    ChatModelSpecialty(
      id: 'files',
      label: 'File & document analysis',
      capabilityIds: {'file-input', 'file-analysis'},
      color: Color(0xFF2DD4BF),
      icon: Icons.description_outlined,
      executableInChat: false,
      unavailableReason: 'File analysis is not yet a dedicated Provider dispatch mode.',
    ),
    ChatModelSpecialty(
      id: 'research',
      label: 'Web & research',
      capabilityIds: {'web-browsing', 'deep-research'},
      color: Color(0xFF818CF8),
      icon: Icons.travel_explore_rounded,
      executableInChat: false,
      unavailableReason: 'Research routing remains separate from ordinary Chat model dispatch.',
    ),
    ChatModelSpecialty(
      id: 'embeddings',
      label: 'Embeddings & semantic search',
      capabilityIds: {'embeddings'},
      color: Color(0xFFA3E635),
      icon: Icons.hub_outlined,
      executableInChat: false,
      unavailableReason: 'No embeddings adapter is available in ordinary Chat yet.',
    ),
  ];

  static const unclassifiedLocal = ChatModelSpecialty(
    id: 'unclassified',
    label: 'Unclassified local models',
    capabilityIds: {'unclassified-model'},
    color: Color(0xFF94A3B8),
    icon: Icons.help_outline_rounded,
    executableInChat: false,
    unavailableReason: 'The model architecture or task specialty could not be identified safely.',
  );

  static const localProviderAll = <ChatModelSpecialty>[...all, unclassifiedLocal];

  static Set<String> capabilitiesOf(Map<String, dynamic> provider) {
    final result = <String>{};
    final direct = provider['capabilities'];
    if (direct is List) {
      result.addAll(direct.whereType<String>());
    }
    final configuration = provider['configuration'];
    if (configuration is Map) {
      final profile = configuration['capability_profile'];
      if (profile is Map && profile['capabilities'] is List) {
        result.addAll((profile['capabilities'] as List).whereType<String>());
      }
    }
    return result;
  }

  static List<ChatModelSpecialty> forProvider(
    Map<String, dynamic> provider,
  ) {
    final capabilities = capabilitiesOf(provider);
    return all
        .where((specialty) =>
            specialty.capabilityIds.any(capabilities.contains))
        .toList(growable: false);
  }

  static ChatModelSpecialty primaryFor(Map<String, dynamic> provider) {
    final specialties = forProvider(provider);
    for (final id in const ['vision', 'text', 'image']) {
      for (final specialty in specialties) {
        if (specialty.id == id) return specialty;
      }
    }
    return specialties.isEmpty
        ? all.first
        : specialties.first;
  }

  static bool canSelect(Map<String, dynamic> provider,
      ChatModelSpecialty specialty) {
    if (!specialty.executableInChat) return false;
    final capabilities = capabilitiesOf(provider);
    if (!specialty.capabilityIds.any(capabilities.contains)) return false;
    final supportsTextChat = capabilities.contains('text-generation') ||
        capabilities.contains('chat');
    if (!supportsTextChat) return false;
    if (specialty.id == 'coding') {
      return capabilities.contains('code-generation');
    }
    if (specialty.id == 'vision') {
      return capabilities.contains('vision') ||
          capabilities.contains('image-input');
    }
    return specialty.id == 'text';
  }
}


class ModelSpecialtySidebar extends StatelessWidget {
  const ModelSpecialtySidebar({
    super.key,
    required this.selectedSpecialtyId,
    required this.counts,
    required this.onSelected,
    required this.sidebarKey,
    this.specialties = ChatModelSpecialty.all,
  });

  final String selectedSpecialtyId;
  final List<ChatModelSpecialty> specialties;
  final Map<String, int> counts;
  final ValueChanged<ChatModelSpecialty> onSelected;
  final Key sidebarKey;

  @override
  Widget build(BuildContext context) {
    return Container(
      key: sidebarKey,
      width: 224,
      decoration: BoxDecoration(
        color: MyAgentTokens.sidebar.withValues(alpha: 0.78),
        borderRadius: BorderRadius.circular(MyAgentTokens.radiusLarge),
        border: Border.all(color: MyAgentTokens.border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          const Padding(
            padding: EdgeInsets.fromLTRB(16, 18, 12, 4),
            child: Text(
              'SPECIALTIES',
              style: TextStyle(
                color: MyAgentTokens.textMuted,
                fontSize: 10,
                fontWeight: FontWeight.w800,
                letterSpacing: 1.15,
              ),
            ),
          ),
          const Padding(
            padding: EdgeInsets.fromLTRB(16, 0, 12, 12),
            child: Text(
              'Filter models by capability',
              style: TextStyle(
                color: MyAgentTokens.textSecondary,
                fontSize: 11,
              ),
            ),
          ),
          const Divider(height: 1, color: MyAgentTokens.border),
          Expanded(
            child: ListView.separated(
              padding: const EdgeInsets.all(10),
              itemCount: specialties.length,
              separatorBuilder: (_, _) => const SizedBox(height: 4),
              itemBuilder: (context, index) {
                final specialty = specialties[index];
                final selected = specialty.id == selectedSpecialtyId;
                final count = counts[specialty.id] ?? 0;
                return Semantics(
                  button: true,
                  selected: selected,
                  label: '${specialty.label}, $count models',
                  child: Material(
                    color: Colors.transparent,
                    child: InkWell(
                      key: ValueKey<String>(
                        'model-specialty-sidebar-${specialty.id}',
                      ),
                      borderRadius: BorderRadius.circular(12),
                      onTap: () => onSelected(specialty),
                      child: AnimatedContainer(
                        duration: MyAgentTokens.animationFast,
                        padding: const EdgeInsets.symmetric(
                          horizontal: 10,
                          vertical: 10,
                        ),
                        decoration: BoxDecoration(
                          color: selected
                              ? MyAgentTokens.primary.withValues(alpha: 0.17)
                              : Colors.transparent,
                          borderRadius: BorderRadius.circular(12),
                          border: Border.all(
                            color: selected
                                ? MyAgentTokens.primaryBright.withValues(
                                    alpha: 0.42,
                                  )
                                : Colors.transparent,
                          ),
                        ),
                        child: Row(
                          children: [
                            Container(
                              width: 32,
                              height: 32,
                              decoration: BoxDecoration(
                                color: specialty.color.withValues(
                                  alpha: selected ? 0.18 : 0.08,
                                ),
                                borderRadius: BorderRadius.circular(10),
                              ),
                              child: Icon(
                                specialty.icon,
                                size: 17,
                                color: specialty.color,
                              ),
                            ),
                            const SizedBox(width: 9),
                            Expanded(
                              child: Text(
                                specialty.label,
                                maxLines: 2,
                                overflow: TextOverflow.ellipsis,
                                style: TextStyle(
                                  color: selected
                                      ? MyAgentTokens.textPrimary
                                      : MyAgentTokens.textSecondary,
                                  fontSize: 11.5,
                                  fontWeight: selected
                                      ? FontWeight.w700
                                      : FontWeight.w500,
                                ),
                              ),
                            ),
                            const SizedBox(width: 5),
                            Container(
                              constraints: const BoxConstraints(minWidth: 22),
                              padding: const EdgeInsets.symmetric(
                                horizontal: 6,
                                vertical: 3,
                              ),
                              decoration: BoxDecoration(
                                color: selected
                                    ? specialty.color.withValues(alpha: 0.18)
                                    : MyAgentTokens.glass,
                                borderRadius: BorderRadius.circular(20),
                              ),
                              child: Text(
                                '$count',
                                textAlign: TextAlign.center,
                                style: TextStyle(
                                  color: selected
                                      ? specialty.color
                                      : MyAgentTokens.textMuted,
                                  fontSize: 10,
                                  fontWeight: FontWeight.w700,
                                ),
                              ),
                            ),
                          ],
                        ),
                      ),
                    ),
                  ),
                );
              },
            ),
          ),
        ],
      ),
    );
  }
}

class ChatModelSelectionResult {
  const ChatModelSelectionResult({
    required this.selectedProviderByTask,
    required this.selectedImageModelId,
    required this.selectedVideoProviderId,
  });

  final Map<String, String> selectedProviderByTask;
  final String? selectedImageModelId;
  final String? selectedVideoProviderId;
}

class ChatModelSelectionDialog extends StatefulWidget {
  const ChatModelSelectionDialog({
    super.key,
    required this.providers,
    required this.selectedProviderByTask,
    this.imageModels = const [],
    this.selectedImageModelId,
    this.videoProviders = const [],
    this.selectedVideoProviderId,
  });

  final List<Map<String, dynamic>> providers;
  final Map<String, String> selectedProviderByTask;
  final List<Map<String, dynamic>> imageModels;
  final String? selectedImageModelId;
  final List<Map<String, dynamic>> videoProviders;
  final String? selectedVideoProviderId;

  @override
  State<ChatModelSelectionDialog> createState() =>
      _ChatModelSelectionDialogState();
}

class _ChatModelSelectionDialogState extends State<ChatModelSelectionDialog> {
  final TextEditingController _searchController = TextEditingController();
  late final Map<String, String> _selectedByTask =
      Map<String, String>.from(widget.selectedProviderByTask);
  String? _selectedImageModelId;
  String? _selectedVideoProviderId;
  late String _selectedSpecialtyId;

  @override
  void initState() {
    super.initState();
    _selectedImageModelId = widget.imageModels.any(
      (model) => model['model_id'] == widget.selectedImageModelId,
    )
        ? widget.selectedImageModelId
        : null;
    _selectedVideoProviderId = widget.videoProviders.any(
      (provider) =>
          provider['provider_id'] == widget.selectedVideoProviderId &&
          provider['enabled'] == true &&
          _isVideoProviderSelectable(provider),
    )
        ? widget.selectedVideoProviderId
        : null;
    _selectedSpecialtyId = _selectedVideoProviderId != null
        ? 'video'
        : _selectedImageModelId != null
            ? 'image'
            : widget.selectedProviderByTask.containsKey('text')
                ? 'text'
                : widget.selectedProviderByTask.containsKey('vision')
                    ? 'vision'
                    : 'text';
  }

  @override
  void dispose() {
    _searchController.dispose();
    super.dispose();
  }

  String _label(Map<String, dynamic> provider) {
    final name = provider['display_name']?.toString().trim();
    return name == null || name.isEmpty
        ? provider['id']?.toString() ?? 'Unnamed model'
        : name;
  }

  List<Map<String, dynamic>> _matchingProviders(
    ChatModelSpecialty specialty,
    String query,
  ) {
    return widget.providers.where((provider) {
      final providerSpecialties = ChatModelSpecialty.forProvider(provider);
      if (!providerSpecialties.any((item) => item.id == specialty.id)) {
        return false;
      }
      final haystack =
          '${_label(provider)} ${provider['id']} ${specialty.label}'.toLowerCase();
      return query.isEmpty || haystack.contains(query);
    }).toList(growable: false);
  }

  List<Map<String, dynamic>> _matchingImageModels(String query) {
    return widget.imageModels.where((model) {
      final id = model['model_id'];
      if (id is! String || id.trim().isEmpty) return false;
      final haystack = [
        id,
        model['repo_id']?.toString() ?? '',
        model['revision']?.toString() ?? '',
        model['display_name']?.toString() ?? '',
        model['folder_id']?.toString() ?? '',
        'Image generation & editing',
      ].join(' ').toLowerCase();
      return query.isEmpty || haystack.contains(query);
    }).toList(growable: false);
  }

  bool _isVideoProviderSelectable(Map<String, dynamic> provider) {
    if (provider['driver_id'] == 'cogvideox-diffusers') {
      // Registration was package-verified. Exact package and signed Runtime
      // readiness are re-resolved by Backend before Chat preflight.
      return provider['package_registered'] == true;
    }
    return provider['components_ready'] == true &&
        provider['runtime_active'] == true;
  }

  List<Map<String, dynamic>> _matchingVideoProviders(String query) {
    return widget.videoProviders.where((provider) {
      if (provider['enabled'] != true) return false;
      final haystack = [
        provider['display_name']?.toString() ?? '',
        provider['model_id']?.toString() ?? '',
        provider['provider_id']?.toString() ?? '',
        'Video generation',
      ].join(' ').toLowerCase();
      return query.isEmpty || haystack.contains(query);
    }).toList(growable: false);
  }

  String _videoProviderLabel(Map<String, dynamic> provider) {
    final name = provider['display_name']?.toString().trim();
    if (name != null && name.isNotEmpty) return name;
    return provider['model_id']?.toString() ?? 'Local video model';
  }

  String _imageModelLabel(Map<String, dynamic> model) {
    final displayName = model['display_name']?.toString().trim();
    if (displayName != null && displayName.isNotEmpty) return displayName;
    final repo = model['repo_id']?.toString().trim();
    final id = model['model_id']?.toString() ?? 'Local image model';
    final revision = model['revision']?.toString() ?? '';
    final shortRevision = revision.length > 8
        ? revision.substring(0, 8)
        : revision;
    final name = repo == null || repo.isEmpty ? id : repo;
    return shortRevision.isEmpty ? name : '$name · $shortRevision';
  }

  @override
  Widget build(BuildContext context) {
    final query = _searchController.text.trim().toLowerCase();
    final viewport = MediaQuery.sizeOf(context);
    final selectedModelCount = _selectedByTask.values.toSet().length +
        (_selectedImageModelId == null ? 0 : 1) + (_selectedVideoProviderId == null ? 0 : 1);
    final selectedRoleCount = _selectedByTask.length +
        (_selectedImageModelId == null ? 0 : 1) + (_selectedVideoProviderId == null ? 0 : 1);
    final activeSpecialty = ChatModelSpecialty.all.firstWhere(
      (specialty) => specialty.id == _selectedSpecialtyId,
    );
    final specialtyCounts = {
      for (final specialty in ChatModelSpecialty.all)
        specialty.id: specialty.id == 'image'
            ? _matchingImageModels(query).length
            : specialty.id == 'video'
                ? _matchingVideoProviders(query).length
                : _matchingProviders(specialty, query).length,
    };

    return Dialog(
      key: const ValueKey<String>('chat-model-selection-dialog'),
      backgroundColor: MyAgentTokens.surfaceRaised,
      surfaceTintColor: Colors.transparent,
      insetPadding: const EdgeInsets.symmetric(horizontal: 24, vertical: 24),
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(24),
        side: BorderSide(
          color: MyAgentTokens.primaryBright.withValues(alpha: 0.22),
        ),
      ),
      child: SizedBox(
        width: (viewport.width - 48).clamp(520.0, 1040.0).toDouble(),
        height: (viewport.height - 48).clamp(420.0, 760.0).toDouble(),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Padding(
              padding: const EdgeInsets.fromLTRB(24, 18, 16, 14),
              child: Row(
                children: [
                  Container(
                    width: 38,
                    height: 38,
                    decoration: BoxDecoration(
                      color: MyAgentTokens.primary.withValues(alpha: 0.16),
                      borderRadius: BorderRadius.circular(12),
                    ),
                    child: const Icon(
                      Icons.add_circle_outline_rounded,
                      color: MyAgentTokens.primaryBright,
                    ),
                  ),
                  const SizedBox(width: 12),
                  const Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          'Add models to Chat',
                          style: TextStyle(
                            fontSize: 18,
                            fontWeight: FontWeight.w700,
                          ),
                        ),
                        SizedBox(height: 2),
                        Text(
                          'Choose a model for each Chat capability',
                          style: TextStyle(
                            color: MyAgentTokens.textMuted,
                            fontSize: 11,
                          ),
                        ),
                      ],
                    ),
                  ),
                  IconButton(
                    key: const ValueKey<String>('chat-model-picker-close'),
                    tooltip: 'Close',
                    onPressed: () => Navigator.of(context).pop(),
                    icon: const Icon(Icons.close_rounded),
                  ),
                ],
              ),
            ),
            const Divider(height: 1, color: MyAgentTokens.border),
            const Padding(
              padding: EdgeInsets.fromLTRB(24, 12, 24, 12),
              child: Text(
                'Text and image understanding use independent Provider assignments and may use different model families. Only a GGUF main model and its own compatible Vision projector must match.',
                key: ValueKey<String>('chat-model-role-independence-guidance'),
                style: TextStyle(
                  color: MyAgentTokens.textSecondary,
                  fontSize: 12,
                  height: 1.4,
                ),
              ),
            ),
            Expanded(
              child: Padding(
                padding: const EdgeInsets.fromLTRB(18, 0, 18, 14),
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    ModelSpecialtySidebar(
                      sidebarKey: const ValueKey<String>(
                        'chat-model-specialty-sidebar',
                      ),
                      selectedSpecialtyId: _selectedSpecialtyId,
                      counts: specialtyCounts,
                      onSelected: (specialty) => setState(
                        () => _selectedSpecialtyId = specialty.id,
                      ),
                    ),
                    const SizedBox(width: 16),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.stretch,
                        children: [
                          TextField(
                            key: const ValueKey<String>(
                              'chat-model-picker-search',
                            ),
                            controller: _searchController,
                            onChanged: (_) => setState(() {}),
                            decoration: InputDecoration(
                              hintText: 'Search models or specialties',
                              prefixIcon: const Icon(Icons.search_rounded),
                              filled: true,
                              fillColor: MyAgentTokens.surfaceInset,
                              border: OutlineInputBorder(
                                borderRadius: BorderRadius.circular(14),
                                borderSide: BorderSide(
                                  color: MyAgentTokens.borderStrong,
                                ),
                              ),
                              enabledBorder: OutlineInputBorder(
                                borderRadius: BorderRadius.circular(14),
                                borderSide: BorderSide(
                                  color: MyAgentTokens.borderStrong,
                                ),
                              ),
                            ),
                          ),
                          const SizedBox(height: 12),
                          Expanded(
                            child: _buildSpecialty(activeSpecialty, query),
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
              ),
            ),
            const Divider(height: 1, color: MyAgentTokens.borderStrong),
            Padding(
              padding: const EdgeInsets.fromLTRB(24, 10, 20, 12),
              child: Row(
                children: [
                  Expanded(
                    child: Text(
                      '$selectedModelCount model${selectedModelCount == 1 ? '' : 's'} · $selectedRoleCount assignment${selectedRoleCount == 1 ? '' : 's'} selected',
                      style: const TextStyle(
                        color: MyAgentTokens.textSecondary,
                        fontSize: 12,
                      ),
                    ),
                  ),
                  TextButton(
                    onPressed: () => Navigator.of(context).pop(),
                    child: const Text('Cancel'),
                  ),
                  const SizedBox(width: 8),
                  FilledButton(
                    key: const ValueKey<String>('chat-model-picker-done'),
                    onPressed: () => Navigator.of(context).pop(
                      ChatModelSelectionResult(
                        selectedProviderByTask:
                            Map<String, String>.unmodifiable(_selectedByTask),
                        selectedImageModelId: _selectedImageModelId,
                        selectedVideoProviderId: _selectedVideoProviderId,
                      ),
                    ),
                    child: const Text('Done'),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildSpecialty(ChatModelSpecialty specialty, String query) {
    if (specialty.id == 'image') {
      return _buildImageGenerationSpecialty(specialty, query);
    }
    if (specialty.id == 'video') {
      return _buildVideoGenerationSpecialty(specialty, query);
    }
    final matches = widget.providers.where((provider) {
      final providerSpecialties = ChatModelSpecialty.forProvider(provider);
      if (!providerSpecialties.any((item) => item.id == specialty.id)) {
        return false;
      }
      final haystack =
          '${_label(provider)} ${provider['id']} ${specialty.label}'.toLowerCase();
      return query.isEmpty || haystack.contains(query);
    }).toList(growable: false);
    return ListView(
      key: const ValueKey<String>('chat-model-picker-list'),
      padding: const EdgeInsets.only(bottom: 14),
      children: [
        Row(
          children: [
            Icon(specialty.icon, size: 17, color: specialty.color),
            const SizedBox(width: 8),
            Expanded(
              child: Text(specialty.label,
                  style: TextStyle(
                    color: specialty.color,
                    fontWeight: FontWeight.w700,
                  )),
            ),
            Text('${matches.length}',
                style: const TextStyle(color: MyAgentTokens.textMuted, fontSize: 11)),
          ],
        ),
        const SizedBox(height: 6),
        if (matches.isEmpty)
          Padding(
            padding: const EdgeInsets.only(left: 25, bottom: 4),
            child: Text(
              'No enabled Provider declares this capability.',
              style: TextStyle(
                  color: MyAgentTokens.textMuted.withValues(alpha: 0.8),
                  fontSize: 11),
            ),
          )
        else
          for (final provider in matches)
            _buildProviderRow(provider, specialty),
        if (!specialty.executableInChat)
          Padding(
            padding: const EdgeInsets.only(left: 25, top: 2),
            child: Text(
              specialty.unavailableReason,
              style: const TextStyle(
                  color: MyAgentTokens.textMuted, fontSize: 11),
            ),
          ),
      ],
    );
  }

  Widget _buildVideoGenerationSpecialty(
    ChatModelSpecialty specialty,
    String query,
  ) {
    final models = _matchingVideoProviders(query);
    return ListView(
      key: const ValueKey<String>('chat-video-model-list'),
      padding: const EdgeInsets.only(bottom: 14),
      children: [
        Row(
          children: [
            Icon(specialty.icon, size: 17, color: specialty.color),
            const SizedBox(width: 8),
            Expanded(
              child: Text(
                specialty.label,
                style: TextStyle(
                  color: specialty.color,
                  fontWeight: FontWeight.w700,
                ),
              ),
            ),
            Text(
              '${models.length}',
              style: const TextStyle(
                color: MyAgentTokens.textMuted,
                fontSize: 11,
              ),
            ),
          ],
        ),
        const SizedBox(height: 6),
        if (models.isEmpty)
          Padding(
            padding: const EdgeInsets.only(left: 25, bottom: 4),
            child: Text(
              query.isEmpty
                  ? 'No enabled local Video Provider. Add Wan 2.2 in Settings → Providers first.'
                  : 'No video models match this search.',
              key: const ValueKey<String>('chat-video-models-empty'),
              style: TextStyle(
                color: MyAgentTokens.textMuted.withValues(alpha: 0.8),
                fontSize: 11,
              ),
            ),
          )
        else
          for (final model in models)
            _buildVideoModelRow(model, specialty),
      ],
    );
  }

  Widget _buildVideoModelRow(
    Map<String, dynamic> model,
    ChatModelSpecialty specialty,
  ) {
    final id = model['provider_id']?.toString() ?? '';
    final selected = _selectedVideoProviderId == id;
    final isCogVideoX = model['driver_id'] == 'cogvideox-diffusers';
    final componentsReady = model['components_ready'] == true;
    final runtimeActive = model['runtime_active'] == true;
    final selectable = id.isNotEmpty && _isVideoProviderSelectable(model);
    final status = isCogVideoX
        ? model['package_registered'] == true
            ? 'CogVideoX T2V · exact signed Linux CUDA Runtime checked before generation.'
            : 'CogVideoX package registration is unavailable.'
        : !componentsReady
            ? 'Required Wan 2.2 VAE/UMT5 components are missing.'
            : !runtimeActive
                ? 'Activate the compatible stable-diffusion.cpp Runtime first.'
                : 'Local Video Provider · Ready for Chat selection';

    return Opacity(
      opacity: selectable ? 1 : 0.55,
      child: CheckboxListTile(
        key: ValueKey<String>('chat-video-model-option-$id'),
        value: selected,
        onChanged: !selectable
            ? null
            : (checked) => setState(() {
                  _selectedVideoProviderId = checked == true ? id : null;
                  if (checked == true) _selectedImageModelId = null;
                }),
        dense: true,
        controlAffinity: ListTileControlAffinity.leading,
        activeColor: specialty.color,
        contentPadding: const EdgeInsets.only(left: 20, right: 8),
        title: Text(
          _videoProviderLabel(model),
          maxLines: 1,
          overflow: TextOverflow.ellipsis,
        ),
        subtitle: Text(
          status,
          maxLines: 2,
          overflow: TextOverflow.ellipsis,
          style: const TextStyle(
            fontSize: 11,
            color: MyAgentTokens.textMuted,
          ),
        ),
      ),
    );
  }

  Widget _buildImageGenerationSpecialty(
    ChatModelSpecialty specialty,
    String query,
  ) {
    final models = _matchingImageModels(query);
    return ListView(
      padding: const EdgeInsets.only(bottom: 14),
      children: [
        Row(
          children: [
            Icon(specialty.icon, size: 17, color: specialty.color),
            const SizedBox(width: 8),
            Expanded(
              child: Text(
                specialty.label,
                style: TextStyle(
                  color: specialty.color,
                  fontWeight: FontWeight.w700,
                ),
              ),
            ),
            Text(
              '${models.length}',
              style: const TextStyle(
                color: MyAgentTokens.textMuted,
                fontSize: 11,
              ),
            ),
          ],
        ),
        const SizedBox(height: 6),
        if (models.isEmpty)
          Padding(
            padding: const EdgeInsets.only(left: 25, bottom: 4),
            child: Text(
              query.isEmpty
                  ? 'No downloaded local image-generation models. Download a model in Local AI Setup first.'
                  : 'No image-generation models match this search.',
              key: const ValueKey<String>('chat-image-models-empty'),
              style: TextStyle(
                color: MyAgentTokens.textMuted.withValues(alpha: 0.8),
                fontSize: 11,
              ),
            ),
          )
        else
          for (final model in models)
            _buildImageModelRow(model, specialty),
      ],
    );
  }

  Widget _buildImageModelRow(
    Map<String, dynamic> model,
    ChatModelSpecialty specialty,
  ) {
    final id = model['model_id'] as String;
    final selected = _selectedImageModelId == id;
    final repo = model['repo_id']?.toString() ?? '';
    final revision = model['revision']?.toString() ?? '';
    final providerAdded = model['provider_id'] is String;
    final providerEnabled = model['provider_enabled'] == true;
    final capabilityState = model['capability_state']?.toString() ?? 'unverified';
    return CheckboxListTile(
      key: ValueKey<String>('chat-image-model-option-$id'),
      value: selected,
      onChanged: (checked) => setState(() {
        _selectedImageModelId = checked == true ? id : null;
        if (checked == true) _selectedVideoProviderId = null;
      }),
      dense: true,
      controlAffinity: ListTileControlAffinity.leading,
      activeColor: specialty.color,
      contentPadding: const EdgeInsets.only(left: 20, right: 8),
      title: Text(
        _imageModelLabel(model),
        maxLines: 1,
        overflow: TextOverflow.ellipsis,
      ),
      subtitle: Text(
        [
          'Downloaded local image-generation model',
          if (providerAdded)
            'Image Provider · ${providerEnabled ? 'Active' : 'Disabled'}',
          if (capabilityState == 'declared')
            'Runtime capability · declared; first generation verifies it',
          if (capabilityState == 'verified')
            'Runtime capability · verified',
          if (revision.isNotEmpty) 'Revision · $revision',
          if (repo.isNotEmpty) 'Repository · $repo',
        ].join(' · '),
        maxLines: 2,
        overflow: TextOverflow.ellipsis,
        style: const TextStyle(
          fontSize: 11,
          color: MyAgentTokens.textMuted,
        ),
      ),
    );
  }

  String _unavailableReason(
    Map<String, dynamic> provider,
    ChatModelSpecialty specialty,
  ) {
    final capabilities = ChatModelSpecialty.capabilitiesOf(provider);
    if (specialty.id == 'coding' &&
        capabilities.contains('code-execution') &&
        !capabilities.contains('code-generation')) {
      return 'Code execution is not available through ordinary Chat.';
    }
    if ((specialty.id == 'text' ||
            specialty.id == 'coding' ||
            specialty.id == 'vision') &&
        !capabilities.contains('text-generation') &&
        !capabilities.contains('chat')) {
      return 'This Provider has no text-generation path for ordinary Chat.';
    }
    return specialty.unavailableReason.isEmpty
        ? 'This model does not expose a supported Chat capability.'
        : specialty.unavailableReason;
  }

  Widget _buildProviderRow(
    Map<String, dynamic> provider,
    ChatModelSpecialty specialty,
  ) {
    final id = provider['id']?.toString() ?? '';
    final selected = _selectedByTask[specialty.id] == id;
    final selectable = ChatModelSpecialty.canSelect(provider, specialty);
    final local = provider['provider_type'] == 'local';
    final configuration = provider['configuration'];
    final projectorPath = configuration is Map
        ? configuration['mmproj_path']?.toString()
        : null;
    final projectorName = projectorPath == null || projectorPath.trim().isEmpty
        ? null
        : projectorPath.replaceAll(String.fromCharCode(92), '/').split('/').last;
    return Opacity(
      opacity: selectable ? 1 : 0.48,
      child: CheckboxListTile(
        key: ValueKey<String>('chat-model-option-$id-${specialty.id}'),
        value: selected,
        onChanged: !selectable || id.isEmpty
            ? null
            : (checked) => setState(() {
                  if (checked == true) {
                    _selectedByTask[specialty.id] = id;
                  } else if (_selectedByTask[specialty.id] == id) {
                    _selectedByTask.remove(specialty.id);
                  }
                }),
        dense: true,
        controlAffinity: ListTileControlAffinity.leading,
        activeColor: specialty.color,
        contentPadding: const EdgeInsets.only(left: 20, right: 8),
        title: Text(_label(provider),
            maxLines: 1, overflow: TextOverflow.ellipsis),
        subtitle: Text(
          selectable
              ? [
                  local
                      ? 'Local Provider · Ready for Chat selection'
                      : 'Provider · Ready for Chat selection',
                  if (projectorName != null) 'Vision sidecar · $projectorName',
                ].join(' · ')
              : _unavailableReason(provider, specialty),
          maxLines: 2,
          overflow: TextOverflow.ellipsis,
          style: const TextStyle(fontSize: 11, color: MyAgentTokens.textMuted),
        ),
      ),
    );
  }
}

class ChatModelChip extends StatefulWidget {
  const ChatModelChip({
    super.key,
    required this.label,
    required this.specialty,
    this.taskRoleSummary,
    required this.active,
    required this.enabled,
    this.onTap,
    required this.onRemove,
  });

  final String label;
  final ChatModelSpecialty specialty;
  final String? taskRoleSummary;
  final bool active;
  final bool enabled;
  final VoidCallback? onTap;
  final VoidCallback onRemove;

  @override
  State<ChatModelChip> createState() => _ChatModelChipState();
}

class _ChatModelChipState extends State<ChatModelChip> {
  bool _hovered = false;

  @override
  Widget build(BuildContext context) {
    return Semantics(
      container: true,
      explicitChildNodes: true,
      button: widget.onTap != null,
      selected: widget.active,
      label: '${widget.label}, ${widget.taskRoleSummary ?? widget.specialty.label}',
      child: MouseRegion(
        onEnter: (_) => setState(() => _hovered = true),
        onExit: (_) => setState(() => _hovered = false),
        child: Stack(
          clipBehavior: Clip.none,
          children: [
            Material(
              color: Colors.transparent,
              child: InkWell(
                borderRadius: BorderRadius.circular(MyAgentTokens.radiusMedium),
                onTap: widget.enabled ? widget.onTap : null,
                child: AnimatedContainer(
                  duration: MyAgentTokens.animationStandard,
                  padding: const EdgeInsets.fromLTRB(11, 6, 11, 6),
                  decoration: BoxDecoration(
                    color: MyAgentTokens.glassFrame,
                    borderRadius: BorderRadius.circular(
                      MyAgentTokens.radiusMedium,
                    ),
                    border: Border.all(color: MyAgentTokens.glassBorder),
                  ),
                  child: Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      ConstrainedBox(
                        constraints: const BoxConstraints(maxWidth: 190),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            Text(
                              widget.label,
                              maxLines: 1,
                              overflow: TextOverflow.ellipsis,
                              style: TextStyle(
                                color: Colors.white.withValues(alpha: 0.94),
                                fontSize: 11,
                                fontWeight: FontWeight.w600,
                              ),
                            ),
                            Text(
                              widget.taskRoleSummary ?? widget.specialty.label,
                              maxLines: 1,
                              overflow: TextOverflow.ellipsis,
                              style: const TextStyle(
                                color: MyAgentTokens.textSecondary,
                                fontSize: 9,
                              ),
                            ),
                          ],
                        ),
                      ),
                    ],
                  ),
                ),
              ),
            ),
            if (_hovered)
              Positioned(
                top: -7,
                right: -8,
                child: Material(
                  color: Colors.black.withValues(alpha: 0.92),
                  shape: const CircleBorder(),
                  elevation: 3,
                  child: IconButton(
                    key: ValueKey<String>('chat-model-chip-remove-${widget.label}'),
                    tooltip: 'Remove model from Chat',
                    visualDensity: VisualDensity.compact,
                    constraints: const BoxConstraints.tightFor(
                      width: 24,
                      height: 24,
                    ),
                    padding: EdgeInsets.zero,
                    onPressed: widget.enabled ? widget.onRemove : null,
                    icon: const Icon(
                      Icons.close_rounded,
                      size: 13,
                      color: MyAgentTokens.textSecondary,
                    ),
                  ),
                ),
              ),
          ],
        ),
      ),
    );
  }
}
