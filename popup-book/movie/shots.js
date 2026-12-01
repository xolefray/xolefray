/* Director's camera shots per spread (vertical 1080x1920).
   Each entry: [lt, target, dur]. lt = seconds since the page landed (use c[i] = caption i start).
   target: 'page' (scene page, slow push-in) | 'full' (whole spread) | { on: [cast names], zoom, dx, dy } (frames those
   characters big, follows them as they move) | { s, cx, cy }. dur = seconds to ease into the shot (0.4 = punch-in).
   Every spread already starts with 'page' after the page lands and ends with 'full' before the next turn. */
(() => {
  const two = { on: ['brian', 'marlin'] };
  const close = (who, zoom = 0.82) => ({ on: [who], zoom });
  const S = Movie.shots;

  S('title', c => [
    [c[1] + 0.9, { on: ['brian', 'marlin'], zoom: 1.05 }, 0.9]
  ]);

  S('walmart', c => [
    [c[2], two, 0.8],
    [c[5], { on: ['brian', 'marlin'], zoom: 0.92 }, 0.6],
    [c[7], close('marlin'), 0.45],
    [c[9], close('brian'), 0.45],
    [c[10], two, 0.6],
    [c[13], { on: ['brian', 'marlin'], zoom: 1.12 }, 0.5]
  ]);

  S('lunch', c => [
    [c[1], two, 0.8],
    [c[2], close('brian', 0.9), 0.45],
    [c[3], two, 0.5],
    [c[6], { on: ['brian', 'marlin'], zoom: 1.08 }, 0.5]
  ]);

  S('adventures', c => [
    [c[1], two, 0.7],
    [c[3], 'page', 0.8],
    [c[4], { on: ['brian', 'marlin', 'oliver'], zoom: 0.95 }, 0.7],
    [c[5], { on: ['sister', 'brian', 'marlin'], zoom: 0.95 }, 0.6],
    [c[8], 'page', 0.7],
    [c[10], close('brian', 0.8), 0.45],
    [c[11], { on: ['brian', 'marlin', 'sister', 'oliver'], zoom: 0.95 }, 0.7]
  ]);

  S('movies', c => [
    [c[1], 'page', 0.6],
    [c[2], close('marlin', 0.9), 0.45],
    [c[4], close('brian', 0.9), 0.45],
    [c[5], { on: ['brian', 'marlin'], zoom: 0.95 }, 0.6],
    [c[6], { on: ['brian', 'marlin'], zoom: 1.05 }, 0.5]
  ]);

  S('fate', c => [
    [c[2], close('marlin', 0.85), 0.6],
    [c[4], { on: ['marlin', 'brian'], zoom: 0.95 }, 0.6],
    [c[5], close('marlin', 0.82), 0.4],
    [c[6], two, 0.6],
    [c[7], { on: ['brian', 'marlin'], zoom: 1.12 }, 0.5]
  ]);

  S('official', c => [
    [c[1], close('marlin', 0.85), 0.5],
    [c[2], close('brian', 0.85), 0.45],
    [c[4], two, 0.6],
    [c[6], { on: ['brian', 'marlin'], zoom: 1.22 }, 0.5]
  ]);

  S('home', c => [
    [c[2], two, 0.7],
    [c[4], close('marlin', 0.85), 0.45],
    [c[5], { on: ['marlin', 'cherry'], zoom: 0.95 }, 0.6],
    [c[6], 'page', 0.7]
  ]);
  S('japan', c => [
    [c[1], close('marlin', 0.9), 0.6],
    [c[2], 'page', 0.7],
    [c[3], two, 0.6],
    [c[4], close('brian', 0.85), 0.45],
    [c[5], close('marlin', 0.8), 0.4]
  ]);

  S('proposal', c => [
    [c[1], close('brian', 0.85), 0.5],
    [c[2], close('marlin', 0.85), 0.4],
    [c[3], 'page', 0.7],
    [c[4], { on: ['brian', 'marlin'], zoom: 1.0 }, 0.45]
  ]);

  S('date', c => [
    [c[4], { on: ['brian', 'marlin'], zoom: 1.12 }, 0.9],
    [c[7], 'page', 0.7],
    [c[8], { on: ['brian', 'marlin'], zoom: 1.05 }, 0.5]
  ]);

  const pair = ['bV', 'bC', 'bP', 'mV', 'mC', 'mW'];
  S('next', c => [
    [c[1], { on: ['oliver', 'cherry'], zoom: 0.85 }, 0.6],
    [c[2], { on: pair, zoom: 1.0 }, 0.6],
    [c[5], 'page', 0.7],
    [c[7], { on: pair, zoom: 1.08 }, 0.6],
    [c.endCard + 0.2, { on: pair.concat(['oliver', 'cherry']), zoom: 0.92 }, 1.4]
  ]);
})();
