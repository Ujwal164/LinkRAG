// A small force-directed layout: linked notes pull together, all notes push apart.
// It starts from a circle and uses no randomness, so a document always looks the same.
// Returns { id: [x, y] } with both values between 0 and 1.

const STEPS = 400;
const GRAVITY = 0.9; // pull to the centre, so notes without links stay near the others

export function forceLayout(nodes, edges) {
  const n = nodes.length;
  if (n === 1) return { [nodes[0].id]: [0.5, 0.5] };

  const index = new Map(nodes.map((node, i) => [node.id, i]));
  const pos = nodes.map((_, i) => {
    const angle = (2 * Math.PI * i) / n;
    return [Math.cos(angle), Math.sin(angle)];
  });
  const springs = edges.map((e) => [index.get(e.source), index.get(e.target), e.weight]);
  const ideal = 1.6 / Math.sqrt(n);

  for (let step = 0; step < STEPS; step++) {
    const push = pos.map(([x, y]) => [-x * GRAVITY, -y * GRAVITY]);

    for (let a = 0; a < n; a++) {
      for (let b = a + 1; b < n; b++) {
        const dx = pos[a][0] - pos[b][0];
        const dy = pos[a][1] - pos[b][1];
        const d2 = Math.max(dx * dx + dy * dy, 1e-4);
        const f = (ideal * ideal) / d2;
        push[a][0] += dx * f;
        push[a][1] += dy * f;
        push[b][0] -= dx * f;
        push[b][1] -= dy * f;
      }
    }
    for (const [a, b, weight] of springs) {
      const dx = pos[a][0] - pos[b][0];
      const dy = pos[a][1] - pos[b][1];
      const f = (Math.hypot(dx, dy) / ideal) * weight * 0.5;
      push[a][0] -= dx * f;
      push[a][1] -= dy * f;
      push[b][0] += dx * f;
      push[b][1] += dy * f;
    }

    const limit = 0.12 * (1 - step / STEPS); // smaller and smaller moves, so it settles
    for (let i = 0; i < n; i++) {
      const size = Math.hypot(push[i][0], push[i][1]) || 1;
      const move = Math.min(size, limit) / size;
      pos[i][0] += push[i][0] * move;
      pos[i][1] += push[i][1] * move;
    }
  }

  const scale = (axis) => {
    const values = pos.map((p) => p[axis]);
    const min = Math.min(...values);
    const range = Math.max(...values) - min || 1;
    return (v) => (v - min) / range;
  };
  const [sx, sy] = [scale(0), scale(1)];
  return Object.fromEntries(nodes.map((node, i) => [node.id, [sx(pos[i][0]), sy(pos[i][1])]]));
}
