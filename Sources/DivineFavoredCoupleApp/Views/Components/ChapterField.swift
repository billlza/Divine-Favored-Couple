import AppKit
import SwiftUI

/// macOS routes the arrow keys to the field editor before SwiftUI can
/// see them. Handle the editor's commands locally, leaving marked text
/// (including the Chinese candidate window) entirely to the input source.
struct ChapterField: NSViewRepresentable {
    @Binding var text: String
    let move: (Int) -> Void
    let submit: () -> Void
    let close: () -> Void

    func makeCoordinator() -> Coordinator { Coordinator(field: self) }

    func makeNSView(context: Context) -> NSTextField {
        let field = NSTextField()
        field.delegate = context.coordinator
        field.isBordered = false
        field.drawsBackground = false
        field.font = .systemFont(ofSize: 16)
        field.textColor = NSColor(Folio.paper)
        field.placeholderAttributedString = NSAttributedString(
            string: "输入章号、地点、人物或原著阅读地址",
            attributes: [.foregroundColor: NSColor(Folio.mist)]
        )
        field.setAccessibilityLabel("按章查找地点")
        field.setContentCompressionResistancePriority(.defaultLow, for: .horizontal)
        field.usesSingleLineMode = true
        field.cell?.isScrollable = true
        return field
    }

    func updateNSView(_ nsView: NSTextField, context: Context) {
        context.coordinator.field = self
        if nsView.stringValue != text, (nsView.currentEditor() as? NSTextView)?.hasMarkedText() != true {
            nsView.stringValue = text
        }
    }

    final class Coordinator: NSObject, NSTextFieldDelegate {
        var field: ChapterField

        init(field: ChapterField) { self.field = field }

        func controlTextDidChange(_ notification: Notification) {
            guard let editor = notification.object as? NSTextField else { return }
            field.text = editor.stringValue
        }

        func control(_ control: NSControl, textView: NSTextView, doCommandBy command: Selector) -> Bool {
            guard !textView.hasMarkedText() else { return false }
            switch command {
            case #selector(NSResponder.moveDown(_:)): field.move(1)
            case #selector(NSResponder.moveUp(_:)): field.move(-1)
            case #selector(NSResponder.insertNewline(_:)): field.submit()
            case #selector(NSResponder.cancelOperation(_:)): field.close()
            default: return false
            }
            return true
        }
    }
}
