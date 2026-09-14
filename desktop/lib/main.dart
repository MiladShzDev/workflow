  const SidebarItem({super.key, required this.icon, required this.title, this.selected = false, required this.onTap});
  @override
  Widget build(BuildContext context) => Material(
    color: Colors.transparent,
    child: ListTile(dense: true, selected: selected, onTap: onTap, leading: Icon(icon, size: 18, color: Colors.white54), title: Text(title, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 12, color: Colors.white70))),
  );
}

class TopBar extends StatelessWidget {
  final bool connected;
  final VoidCallback onRefresh;
  final VoidCallback onToggleSidebar;
  const TopBar({super.key, required this.connected, required this.onRefresh, required this.onToggleSidebar});
  @override
  Widget build(BuildContext context) => Container(height: 62, decoration: const BoxDecoration(color: background, border: Border(bottom: BorderSide(color: border))), padding: const EdgeInsets.symmetric(horizontal: 18), child: Row(children: [IconButton(onPressed: onToggleSidebar, icon: const Icon(Icons.menu_rounded, color: Colors.white60)), const SizedBox(width: 8), const Text('Coding Agent', style: TextStyle(fontSize: 15, fontWeight: FontWeight.w600)), const Spacer(), Container(padding: const EdgeInsets.symmetric(horizontal: 11, vertical: 7), decoration: BoxDecoration(color: surface, borderRadius: BorderRadius.circular(20), border: Border.all(color: border)), child: Row(children: [Container(width: 7, height: 7, decoration: BoxDecoration(color: connected ? Colors.green : Colors.orange, shape: BoxShape.circle)), const SizedBox(width: 8), Text(connected ? 'Agent online' : 'Agent offline', style: const TextStyle(fontSize: 12, color: Colors.white70))])), IconButton(onPressed: onRefresh, icon: const Icon(Icons.refresh_rounded, color: Colors.white54)), IconButton(onPressed: () { Navigator.push(context, MaterialPageRoute(builder: (_) => const ProviderPanel())); }, icon: const Icon(Icons.smart_toy_outlined, color: Colors.white54))]));
}

class StatusBar extends StatelessWidget {
  const StatusBar({super.key});
  @override
  Widget build(BuildContext context) => Container(height: 34, padding: const EdgeInsets.symmetric(horizontal: 16), decoration: const BoxDecoration(color: sidebar, border: Border(top: BorderSide(color: border))), child: const Row(children: [Icon(Icons.smart_toy_outlined, size: 14, color: Colors.white38), SizedBox(width: 7), Text('MyAgent', style: TextStyle(color: Colors.white38, fontSize: 11)), SizedBox(width: 16), Text('Model: Auto', style: TextStyle(color: Colors.white38, fontSize: 11)), Spacer(), Text('Local Agent', style: TextStyle(color: Colors.white38, fontSize: 11))]));
}
