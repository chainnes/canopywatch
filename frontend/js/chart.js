function drawTimeSeries(canvas, observations) {
  const ctx = canvas.getContext("2d");
  const width = canvas.width;
  const height = canvas.height;
  ctx.clearRect(0, 0, width, height);
  ctx.fillStyle = "#0a1b14";
  ctx.fillRect(0, 0, width, height);

  if (!observations || observations.length === 0) {
    ctx.fillStyle = "#9cb8a8";
    ctx.fillText("No time series loaded", 16, 28);
    return;
  }

  const pad = { l: 36, r: 12, t: 16, b: 28 };
  const values = observations.flatMap((item) => [item.ndvi, item.evi]);
  const min = Math.min(...values, 0.3);
  const max = Math.max(...values, 0.85);
  const x = (i) => pad.l + (i / (observations.length - 1)) * (width - pad.l - pad.r);
  const y = (v) => pad.t + (1 - (v - min) / (max - min || 1)) * (height - pad.t - pad.b);

  ctx.strokeStyle = "#245c40";
  ctx.lineWidth = 1;
  for (let i = 0; i < 4; i += 1) {
    const gy = pad.t + ((height - pad.t - pad.b) * i) / 3;
    ctx.beginPath();
    ctx.moveTo(pad.l, gy);
    ctx.lineTo(width - pad.r, gy);
    ctx.stroke();
  }

  function plot(key, color) {
    ctx.beginPath();
    observations.forEach((item, i) => {
      const px = x(i);
      const py = y(item[key]);
      if (i === 0) ctx.moveTo(px, py);
      else ctx.lineTo(px, py);
    });
    ctx.strokeStyle = color;
    ctx.lineWidth = 2;
    ctx.stroke();
  }

  plot("evi", "#e0b14a");
  plot("ndvi", "#3dbe74");

  ctx.fillStyle = "#9cb8a8";
  ctx.font = "11px sans-serif";
  ctx.fillText(observations[0].observed_on.slice(0, 7), pad.l, height - 8);
  ctx.fillText(observations[observations.length - 1].observed_on.slice(0, 7), width - 70, height - 8);
}

window.drawTimeSeries = drawTimeSeries;
