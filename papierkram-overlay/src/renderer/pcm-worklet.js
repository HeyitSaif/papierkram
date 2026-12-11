// Mic -> 16 kHz mono Int16 frames of ~200 ms for /voice/live (API_GUIDE §5), plus a loudness level for the
// silence stop. Same downsampling as playground.html section 6.
class Down16k extends AudioWorkletProcessor {
  constructor() { super(); this.buf = []; this.ratio = sampleRate / 16000; this.pos = 0; this.sum = 0; this.n = 0; }
  process(inputs) {
    const ch = inputs[0][0];
    if (!ch) return true;
    for (let i = 0; i < ch.length; i++) { this.sum += ch[i] * ch[i]; this.n++; }
    for (; this.pos < ch.length; this.pos += this.ratio) this.buf.push(ch[Math.floor(this.pos)]);
    this.pos -= ch.length;
    if (this.buf.length >= 3200) {
      const out = new Int16Array(this.buf.length);
      for (let i = 0; i < out.length; i++) out[i] = Math.max(-1, Math.min(1, this.buf[i])) * 0x7fff;
      const rms = Math.sqrt(this.sum / Math.max(1, this.n));
      this.port.postMessage({ pcm: out.buffer, rms }, [out.buffer]);
      this.buf = []; this.sum = 0; this.n = 0;
    }
    return true;
  }
}
registerProcessor("down16k", Down16k);
