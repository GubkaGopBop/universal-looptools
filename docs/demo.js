const demo = document.querySelector('#demo');
const toggle = document.querySelector('#toggle');
let playing = !matchMedia('(prefers-reduced-motion: reduce)').matches;

function render() {
  demo.src = playing ? 'assets/universal-looptools-demo.gif' : 'assets/preview.png';
  toggle.textContent = playing ? 'Stop animation' : 'Play demo';
}

render();
toggle.hidden = false;
toggle.addEventListener('click', () => {
  playing = !playing;
  render();
});
