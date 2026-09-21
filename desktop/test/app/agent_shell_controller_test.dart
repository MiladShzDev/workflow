import 'package:flutter_test/flutter_test.dart';

import 'package:desktop/app/agent_shell_controller.dart';

void main() {
  test('initializes presentation state from workspace entries', () {
    final controller = AgentShellController(
      initialWorkspaceEntries: const [
        {'path': 'lib', 'type': 'directory'},
      ],
    );

    expect(controller.connected, isFalse);
    expect(controller.sidebarCollapsed, isFalse);
    expect(controller.workspace, 'No workspace selected');
    expect(controller.workspaceEntries, hasLength(1));
    expect(controller.selectedTask, isNull);
    expect(controller.selectedExecution, isNull);
    expect(controller.taskRunning, isFalse);

    controller.dispose();
  });

  test('shell presentation controls mutate only presentation state', () {
    final controller = AgentShellController();

    controller.toggleSidebar();
    expect(controller.sidebarCollapsed, isTrue);

    controller.setOpenedFile('README.md', '# MyAgent');
    expect(controller.openedFilePath, 'README.md');
    expect(controller.openedFileContent, '# MyAgent');

    controller.clearSelection();
    expect(controller.selectedTask, isNull);
    expect(controller.selectedExecution, isNull);

    controller.dispose();
  });
}
