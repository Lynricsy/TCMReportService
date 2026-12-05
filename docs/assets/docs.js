// 为每个代码块添加“复制”按钮；注释行（.c）不会被复制
document.querySelectorAll('.code').forEach((block) => {
  const pre = block.querySelector('pre');
  const button = document.createElement('button');
  button.type = 'button';
  button.className = 'copy';
  button.textContent = '复制';
  button.setAttribute('aria-label', '复制这段命令');
  button.addEventListener('click', async () => {
    const clone = pre.cloneNode(true);
    clone.querySelectorAll('.c').forEach((comment) => comment.remove());
    const text = clone.textContent.replace(/[ \t]+$/gm, '').replace(/\n{2,}/g, '\n').trim();
    try {
      await navigator.clipboard.writeText(text);
      button.textContent = '已复制';
    } catch {
      button.textContent = '复制失败';
    }
    setTimeout(() => { button.textContent = '复制'; }, 1600);
  });
  block.appendChild(button);
});
