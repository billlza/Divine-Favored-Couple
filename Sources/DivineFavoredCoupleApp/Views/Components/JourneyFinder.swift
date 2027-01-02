import AppKit
import GameKernel
import SwiftUI

/// The atlas is not a chapter-number slider. A location may cite several
/// pages, including two different pages with the same printed number.
struct JourneySources: View {
    let stop: CangyunJourney.Stop

    var body: some View {
        HStack(spacing: 12) {
            Link(destination: stop.source) {
                Label(stop.chapter, systemImage: "book.pages")
            }
            .accessibilityLabel("打开原著，" + stop.primary.title)
            if !stop.related.isEmpty {
                Menu {
                    ForEach(stop.readings) { citation in
                        Link(citation.title, destination: citation.url)
                    }
                } label: {
                    Text("全部出处 · \(stop.readings.count)")
                }
                .menuStyle(.borderlessButton)
                .fixedSize()
                .accessibilityLabel("查看这处场景的全部原著章节")
            }
        }
        .foregroundStyle(Folio.brass)
        .font(.caption)
    }
}

/// Hold the query and cursor outside the live atlas selection. Keystrokes
/// never kick off a USD import or move a player between checkpoints.
struct JourneyFinder: View {
    let current: CangyunJourney.Stop
    let select: (CangyunJourney.Stop) -> Void

    @Binding var query: String
    @State private var cursor: String?
    @FocusState private var editing: Bool
    @Environment(\.dismiss) private var dismiss

    var body: some View {
        let matches = CangyunJourney.search(query)
        let selected = matches.first(where: { $0.id == cursor }) ?? matches.first
        VStack(alignment: .leading, spacing: 16) {
            HStack(spacing: 12) {
                CangyunMark().frame(width: 34, height: 34).foregroundStyle(Folio.brass)
                Text("按章寻景").font(Folio.title(27)).tracking(2).foregroundStyle(Folio.paper)
                Spacer()
                FolioCommand(title: "返回图志", key: "Esc") { dismiss() }
                    .keyboardShortcut(.cancelAction)
            }
            HStack(spacing: 10) {
                Image(systemName: "magnifyingglass").accessibilityHidden(true)
                ChapterField(text: $query, move: { offset in
                    guard let selected, let index = matches.firstIndex(where: { $0.id == selected.id })
                    else { return }
                    let next = index + offset
                    if matches.indices.contains(next) { cursor = matches[next].id }
                }, submit: { if let selected { open(selected) } }, close: { dismiss() })
                .focused($editing)
                if !query.isEmpty {
                    Button {
                        query = ""
                        editing = true
                    } label: { Image(systemName: "xmark.circle.fill") }
                    .buttonStyle(.plain).accessibilityLabel("清除查找内容")
                }
            }
            .foregroundStyle(Folio.brass)
            .padding(12).background(Folio.ink)
            .overlay { Rectangle().strokeBorder(Folio.rule) }
            HStack {
                Text("共 \(matches.count) 景").foregroundStyle(Folio.brass).monospacedDigit()
                Spacer()
                Text("章号按实际出处匹配，同号篇目分开列出")
            }
            .font(.caption).foregroundStyle(Folio.mist)

            if matches.isEmpty {
                VStack(spacing: 12) {
                    Image(systemName: "book.closed").font(.title2).foregroundStyle(Folio.brass)
                    Text("图志中没有匹配的地点").font(Folio.title(21)).foregroundStyle(Folio.paper)
                    Text("可改搜章号或人物姓名，也可清除搜索查看全部地点。").foregroundStyle(Folio.mist)
                }
                .frame(maxWidth: .infinity, maxHeight: .infinity)
            } else {
                ScrollViewReader { proxy in
                    ScrollView {
                        LazyVStack(spacing: 4) {
                            ForEach(matches) { stop in
                                result(stop, active: stop.id == selected?.id)
                                    .id(stop.id)
                            }
                        }
                    }
                    .onAppear { if let selected { proxy.scrollTo(selected.id, anchor: .center) } }
                    .onChange(of: selected?.id) { _, id in
                        if let id { proxy.scrollTo(id) }
                    }
                }
            }
            Rectangle().fill(Folio.rule).frame(height: 1)
            HStack {
                KeyLegend(key: "↑ ↓")
                Text("选择地点")
                KeyLegend(key: "↵")
                Text("在图志中查看")
                Spacer()
                Text("查找不会移动角色")
            }
            .font(.caption).foregroundStyle(Folio.mist)
        }
        .padding(24)
        .frame(width: 648, height: 514)
        .background(Folio.deep)
        .colorScheme(.dark)
        .onAppear {
            if query.isEmpty { cursor = current.id }
            editing = true
        }
        .onChange(of: query) { _, value in
            cursor = value.isEmpty ? current.id : nil
        }
    }

    private func result(_ stop: CangyunJourney.Stop, active: Bool) -> some View {
        Button {
            open(stop)
        } label: {
            VStack(alignment: .leading, spacing: 6) {
                HStack(spacing: 10) {
                    Text(stop.name).lineLimit(1).font(Folio.title(18)).foregroundStyle(Folio.paper)
                    Spacer(minLength: 4)
                    Text(stop.chapter).font(.caption).foregroundStyle(Folio.brass)
                }
                Text(stop.summary).font(.system(size: 13)).foregroundStyle(Folio.mist).lineLimit(2)
                    .multilineTextAlignment(.leading).lineSpacing(3)
            }
            .padding(.horizontal, 14).padding(.vertical, 11)
            .background(active ? Folio.brass.opacity(0.12) : Folio.ink.opacity(0.62))
            .overlay(alignment: .leading) {
                if active { Rectangle().fill(Folio.brass).frame(width: 2) }
            }
            .contentShape(Rectangle())
        }
        .buttonStyle(.plain)
        .accessibilityAddTraits(active ? .isSelected : [])
    }

    private func open(_ stop: CangyunJourney.Stop) {
        select(stop)
        dismiss()
    }
}
