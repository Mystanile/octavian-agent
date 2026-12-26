// Runs on the sound thread: hands the microphone's sound to the page in small pieces.
registerProcessor('ear', class extends AudioWorkletProcessor {
  piece = new Float32Array(1024); filled = 0;
  process([[sound]]) {
    for (const s of sound ?? []) {
      this.piece[this.filled++] = s;
      if (this.filled === 1024) { this.port.postMessage(this.piece.slice()); this.filled = 0; }
    }
    return true;
  }
});
