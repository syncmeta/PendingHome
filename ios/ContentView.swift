import SwiftUI
import Charts

struct Memo: Codable, Identifiable, Equatable {
    var id = UUID()
    var title = ""
    var detail = ""
    var personal = true
}

@MainActor
struct ContentView: View {
    @AppStorage("home.notes") private var stored = Data()
    @AppStorage("home.theme") private var theme = 0
    @AppStorage("home.output") private var phone = false
    @AppStorage("home.volume") private var volume = 0.65
    @State private var notes = [Memo(title: "备用车钥匙", detail: "客厅电视柜左侧第二个抽屉", personal: false), Memo(title: "咖啡偏好", detail: "冰美式，不加糖")]
    @State private var brightness = 60.0
    @State private var curtain = 100.0
    @State private var tv = false
    @State private var cooling = true
    @State private var temperature = 26
    @State private var message = ""

    @State private var connected = true
    @State private var task: Task<Void, Never>?
    @State private var typing = false
    @StateObject private var meter = LevelMeter()
    @State private var log: [String] = []
    @State private var page = 0

    var body: some View {
        Group {
            if page == 0 {
                conversation
            } else {
                NavigationStack {
                    Group {
                        if page == 1 { dashboard } else { settings }
                    }
                    .background(base.ignoresSafeArea())
                    .navigationTitle(page == 1 ? "数据" : "设置")
                    .toolbar {
                        ToolbarItem(placement: .topBarTrailing) {
                            Button("返回首页", systemImage: "xmark") { page = 0 }
                        }
                    }
                }
            }
        }
        .foregroundStyle(ink)
        .tint(ink)
        .preferredColorScheme(theme == 0 ? nil : (theme == 1 ? .light : .dark))
        .onAppear {
            if let saved = try? JSONDecoder().decode([Memo].self, from: stored) { notes = saved }
        }
        .onChange(of: notes) { _, value in
            if let bytes = try? JSONEncoder().encode(value) { stored = bytes }
        }
        .onChange(of: page) { _, _ in stop() }
        .alert("文字输入", isPresented: $typing) {
            TextField("例如，车钥匙在哪？", text: $message)
            Button("取消", role: .cancel) {}
            Button("发送") { start(message); message = "" }
        }
    }

    @State private var held = false
    @State private var since = Date()
    @Environment(\.accessibilityReduceMotion) private var reduced
    @Environment(\.scenePhase) private var lifecycle
    @Environment(\.colorScheme) private var appearance
    @GestureState private var pressing = false

    struct Turn: Identifiable {
        let id: UUID
        let prompt: String
        var answer: String
    }
    @State private var turns = [Turn(id: UUID(), prompt: "客厅现在多少度？", answer: "客厅温度是 24.5 °C。")]
    @State private var voiceID = UUID()
    @Namespace private var sending
    private var phrase: String {
        turns.last?.prompt == "帮我开启观影模式" ? "打开客厅灯" : "帮我开启观影模式"
    }

    @ViewBuilder
    func glass(_ radius: CGFloat) -> some View {
        let shape = RoundedRectangle(cornerRadius: radius, style: .continuous)
        #if compiler(>=6.2)
        if #available(iOS 26, *) {
            Color.clear.glassEffect(.clear, in: shape)
        } else {
            fallbackGlass(shape)
        }
        #else
        fallbackGlass(shape)
        #endif
    }

    func fallbackGlass(_ shape: RoundedRectangle) -> some View {
        shape.fill(.ultraThinMaterial)
            .overlay(shape.stroke(.white.opacity(0.55), lineWidth: 1))
            .shadow(color: .black.opacity(0.07), radius: 12, y: 7)
    }

    var transcript: some View {
        ScrollViewReader { reader in
            ScrollView {
                VStack(alignment: .leading, spacing: 22) {
                    ForEach(turns) { item in
                        VStack(alignment: .leading, spacing: 12) {
                            Text(item.prompt)
                                .font(.body)
                                .padding(.horizontal, 16).padding(.vertical, 10)
                                .background(bubble, in: RoundedRectangle(cornerRadius: 21))
                                .matchedGeometryEffect(id: item.id, in: sending, anchor: .topLeading)
                            if !item.answer.isEmpty {
                                Text(item.answer).font(.title3).lineSpacing(5)
                            }
                        }
                    }
                    Color.clear.frame(height: 1).id("tail")
                }.frame(maxWidth: .infinity, alignment: .leading).padding(.horizontal, 24).padding(.top, 70)
            }
            .onChange(of: turns.count) { _, _ in reader.scrollTo("tail", anchor: .bottom) }
            .onChange(of: turns.last?.answer) { _, _ in reader.scrollTo("tail", anchor: .bottom) }
        }
    }

    var conversation: some View {
        GeometryReader { proxy in
            let h = max(95, proxy.size.height * 0.31)
            let inset = proxy.safeAreaInsets
            ZStack(alignment: .bottom) {
                transcript.padding(.bottom, h + 32)
                topBar.frame(maxHeight: .infinity, alignment: .top)
                ZStack {
                    glass(pressing ? 0 : 40)
                    WaveGlyph(meter: meter, active: pressing)
                        .frame(maxHeight: .infinity, alignment: pressing ? .bottom : .center)
                        .padding(.bottom, pressing ? inset.bottom + 12 : 0)
                    if pressing && meter.unavailable {
                        Text("麦克风不可用").font(.footnote)
                    }
                }
                .frame(width: pressing ? proxy.size.width + inset.leading + inset.trailing : proxy.size.width - 32,
                       height: pressing ? proxy.size.height + inset.top + inset.bottom : h)
                .offset(x: pressing ? (inset.trailing - inset.leading) / 2 : 0, y: pressing ? inset.bottom : -16)
                .animation(reduced ? nil : .spring(duration: 0.42, bounce: 0.08), value: pressing)
                .allowsHitTesting(false)
                if held {
                    TimelineView(.periodic(from: since, by: 0.15)) { clock in
                        let n = max(1, Int(clock.date.timeIntervalSince(since) / 0.15) + 1)
                        Text(String(phrase.prefix(n))).font(.title2.weight(.medium))
                    }
                    .matchedGeometryEffect(id: voiceID, in: sending, anchor: .topLeading)
                    .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
                    .padding(.top, 68).padding(.horizontal, 24)
                    .allowsHitTesting(false)
                }
                Color.clear.frame(height: h)
                    .contentShape(Rectangle())
                    .sensoryFeedback(trigger: pressing) { _, down -> SensoryFeedback? in
                        guard lifecycle == .active else { return nil }
                        return down ? .impact(weight: .light, intensity: 0.8) : .impact(weight: .light, intensity: 0.35)
                    }
                    .gesture(DragGesture(minimumDistance: 0)
                        .updating($pressing) { _, state, _ in state = true }
                        .onChanged { _ in
                            if !held {
                                stop()
                                since = Date()
                                voiceID = UUID()
                                held = true
                                meter.start()
                            }
                        }
                        .onEnded { _ in
                            meter.stop()
                            let send = held && lifecycle == .active && Date().timeIntervalSince(since) > 0.2
                            withAnimation(reduced ? nil : .spring(duration: 0.46, bounce: 0.08)) {
                                held = false
                                if send { start(phrase, id: voiceID) }
                            }
                        })
                    .accessibilityElement()
                    .accessibilityLabel("语音输入")
                    .accessibilityAddTraits(.isButton)
                    .accessibilityAction { start(phrase) }
                    .padding(16)
            }
            .frame(width: proxy.size.width, height: proxy.size.height)
            .background(base.ignoresSafeArea())
        }
        .onDisappear { meter.stop() }
        .onChange(of: pressing) { _, down in if !down { held = false; meter.stop() } }
        .onChange(of: lifecycle) { _, state in if state != .active { held = false; meter.stop(); stop() } }
    }

    var topBar: some View {
            HStack {
                Circle()
                    .fill(connected ? Color.mint : Color.gray)
                    .frame(width: 10, height: 10)
                    .padding(5)
                    .background((connected ? Color.mint : Color.gray).opacity(0.1), in: Circle())
                    .padding(.leading, 10)
                    .accessibilityLabel(connected ? "客厅已连接" : "客厅未连接")
                Spacer()
                Button { page = 1 } label: {
                    Image(systemName: "chart.bar").font(.title3).frame(width: 44, height: 44)
                }.buttonStyle(.plain).background(base.opacity(0.86), in: Circle()).accessibilityLabel("数据")
                Button { page = 3 } label: {
                    Image(systemName: "gearshape").font(.title3).frame(width: 44, height: 44)
                }.buttonStyle(.plain).background(base.opacity(0.86), in: Circle()).accessibilityLabel("设置")
            }
            .padding(.horizontal, 16).padding(.top, 10)
    }

    var audio: some View {
        Section("模拟音频输出") {
            Picker("位置", selection: $phone) {
                Text("客厅音响").tag(false)
                Text("此 iPhone").tag(true)
            }.pickerStyle(.segmented)
            Slider(value: $volume)
        }
    }

    private var dark: Bool { theme == 2 || (theme == 0 && appearance == .dark) }
    private var base: Color { dark ? Color(red: 0.145, green: 0.106, blue: 0.09) : Color(white: 0.97) }
    private var card: Color { dark ? Color(red: 0.20, green: 0.15, blue: 0.13) : .white }
    private var bubble: Color { dark ? Color(red: 0.26, green: 0.20, blue: 0.17) : Color(white: 0.92) }
    private var ink: Color { dark ? Color(red: 0.96, green: 0.93, blue: 0.89) : Color(white: 0.16) }

    @State private var humidity = false
    private var dashboard: some View {
        let readings: [Double] = humidity ? [52,53,55,57,58,57,55,54,52,53,55,56] : [22,21.7,21.5,22,22.9,23.4,23.2,24,24.8,25.1,24.6,24.5]
        return ScrollView {
            VStack(alignment: .leading, spacing: 16) {
                Text(connected ? "客厅 · 模拟数据" : "客厅 · 离线，显示上次数据").foregroundStyle(.secondary)
                HStack {
                    metric("温度", "24.5 °C", false)
                    metric("湿度", "56%", true)
                }
                VStack(alignment: .leading) {
                    Text(humidity ? "湿度趋势 · 近 12 小时" : "温度趋势 · 近 12 小时")
                    Chart(readings.indices, id: \.self) { index in
                        LineMark(x: .value("时段", index), y: .value("读数", readings[index]))
                            .foregroundStyle(ink)
                    }
                    .chartYScale(domain: .automatic(includesZero: false))
                    .chartXAxis(.hidden)
                    .frame(height: 118)
                }.padding().background(card, in: RoundedRectangle(cornerRadius: 20))
                Text("设备状态").font(.headline)
                VStack(spacing: 14) {
                    LabeledContent("主灯", value: "\(Int(brightness))%")
                    Divider()
                    LabeledContent("窗帘", value: curtain == 0 ? "已关闭" : "\(Int(curtain))%")
                    Divider()
                    LabeledContent("电视", value: tv ? "已开启" : "已关闭")
                    Divider()
                    LabeledContent("空调", value: cooling ? "\(temperature) °C" : "已关闭")
                }.padding().background(card, in: RoundedRectangle(cornerRadius: 20))
                LabeledContent("本次交互", value: "\(log.count) 条").padding().background(card, in: RoundedRectangle(cornerRadius: 20))
            }.padding()
        }
    }

    func metric(_ label: String, _ value: String, _ wet: Bool) -> some View {
        Button { humidity = wet } label: {
            VStack(alignment: .leading, spacing: 8) {
                Text(label).font(.subheadline).foregroundStyle(.secondary)
                Text(value).font(.title2.weight(.semibold))
            }.frame(maxWidth: .infinity, alignment: .leading).padding()
                .background(card, in: RoundedRectangle(cornerRadius: 20))
                .overlay(RoundedRectangle(cornerRadius: 20).stroke(ink.opacity(wet == humidity ? 0.6 : 0)))
        }.buttonStyle(.plain)
    }

    var settings: some View {
        Form {
            Section("外观") {
                Picker("外观", selection: $theme) {
                    Text("跟随系统").tag(0)
                    Text("浅色").tag(1)
                    Text("深色").tag(2)
                }.pickerStyle(.segmented)
            }.listRowBackground(card)
            audio.listRowBackground(card)
            Section("家庭中枢") {
                Toggle("模拟客厅连接", isOn: $connected).tint(.gray)
                NavigationLink("历史记录") {
                    List(log.indices, id: \.self) { Text(log[$0]).listRowBackground(card) }
                        .scrollContentBackground(.hidden).background(base).navigationTitle("历史记录")
                }
                Button("文字输入") { page = 0; typing = true }
            }.listRowBackground(card)
            Text("麦克风只用于检测音量，不保存录音。转写、回复和设备数据为模拟内容。").font(.footnote).listRowBackground(card)
        }.scrollContentBackground(.hidden)
    }

    func scene(_ movie: Bool) { brightness = movie ? 20 : 0; curtain = 0; tv = movie }
    func stop() { task?.cancel(); task = nil }
    func start(_ text: String, id: UUID = UUID()) {
        guard !text.isEmpty else { return }
        stop()
        turns.append(Turn(id: id, prompt: text, answer: connected ? "" : "暂时无法连接客厅"))
        guard connected else { return }
        task = Task { @MainActor in
            do {
                try await Task.sleep(for: .seconds(1))
                let caption: String
                if text.contains("观影") { scene(true); caption = "灯光已调至 20%，窗帘已关闭。" }
                else if text.contains("晚安") { scene(false); caption = "已关闭灯光、电视和窗帘。" }
                else if text.contains("灯") { brightness = text.contains("关") ? 0 : 80; caption = "灯光 \(Int(brightness))%" }
                else if text.hasPrefix("记住"), text.count > 2 {
                    notes.insert(Memo(title: "备忘", detail: String(text.dropFirst(2))), at: 0)
                    caption = "已存入个人记忆。"
                } else {
                    let key = String(text.prefix(2))
                    caption = notes.first { ($0.title + $0.detail).contains(key) }?.detail ?? "试试「开启观影模式」"
                }
                log.insert(text + "\n" + caption, at: 0)
                for character in caption {
                    try await Task.sleep(for: .milliseconds(42))
                    guard let index = turns.firstIndex(where: { $0.id == id }) else { return }
                    turns[index].answer.append(character)
                }
                stop()
            } catch { return }
        }
    }
}
