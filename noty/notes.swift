// Играет ноты записанными инструментами macOS. swiftc -O notes.swift -o notes && ./notes список.json папка
// Список: [{"p":программа,"n":нота,"v":сила,"d":секунды,"bank":121|120,"f":"имя"}]. Выход: сырой f32 моно 48 кГц.
import AVFoundation
struct Q: Codable { let p, n, v, bank: Int; let d: Double; let f: String }
let qs = try JSONDecoder().decode([Q].self, from: Data(contentsOf: URL(fileURLWithPath: CommandLine.arguments[1])))
let dir = CommandLine.arguments[2], sr = 48000.0
let dls = URL(fileURLWithPath: "/System/Library/Components/CoreAudio.component/Contents/Resources/gs_instruments.dls")
let fmt = AVAudioFormat(standardFormatWithSampleRate: sr, channels: 2)!
for (key, group) in Dictionary(grouping: qs, by: { $0.bank*1000 + $0.p }) {
  let eng = AVAudioEngine(), smp = AVAudioUnitSampler(); eng.attach(smp); eng.connect(smp, to: eng.mainMixerNode, format: fmt)
  try eng.enableManualRenderingMode(.offline, format: fmt, maximumFrameCount: 512); try eng.start()
  try smp.loadSoundBankInstrument(at: dls, program: UInt8(key % 1000), bankMSB: UInt8(key/1000), bankLSB: 0)
  let buf = AVAudioPCMBuffer(pcmFormat: eng.manualRenderingFormat, frameCapacity: 512)!
  func run(_ sec: Double, _ out: inout [Float]) throws { var left = Int(sec*sr); while left > 0 { let c = AVAudioFrameCount(min(512, left)); _ = try eng.renderOffline(c, to: buf); let l = buf.floatChannelData![0], r = buf.floatChannelData![1]; for i in 0..<Int(c) { out.append((l[i]+r[i])*0.5) }; left -= Int(c) } }
  var trash: [Float] = []; try run(0.3, &trash)
  for q in group { var o: [Float] = []; smp.startNote(UInt8(q.n), withVelocity: UInt8(q.v), onChannel: 0); try run(q.d, &o); smp.stopNote(UInt8(q.n), onChannel: 0); try run(1.6, &o); o.withUnsafeBytes { p in try! Data(p).write(to: URL(fileURLWithPath: dir+"/"+q.f)) }; smp.sendController(120, withValue: 0, onChannel: 0); try run(0.2, &trash) }
  eng.stop()
}
