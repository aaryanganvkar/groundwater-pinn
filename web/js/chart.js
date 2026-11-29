export function createChart(canvas, months, onPick) {
  const forecastStart = months.findIndex(m => m.kind === 'forecast');
  const labels = months.map(m => m.month);

  const chart = new Chart(canvas.getContext('2d'), {
    type: 'line',
    data: {
      labels,
      datasets: [
        {
          label: 'upper',
          data: [],
          borderColor: 'rgba(0,0,0,0)',
          backgroundColor: 'rgba(0,0,0,0)',
          pointRadius: 0, borderWidth: 0, fill: false,
        },
        {
          label: 'range',
          data: [],
          borderColor: 'rgba(0,0,0,0)',
          backgroundColor: 'rgba(58,120,184,0.18)',
          pointRadius: 0, borderWidth: 0, fill: 'between',
        },
        {
          label: 'mean depth',
          data: [],
          borderColor: '#3A78B8',
          backgroundColor: '#3A78B8',
          pointRadius: 0, borderWidth: 2, fill: false,
        },
        {
          label: 'current',
          data: [],
          borderColor: '#A85A25',
          backgroundColor: '#A85A25',
          pointRadius: 4, showLine: false, fill: false,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      animation: false,
      plugins: {
        legend: { display: false },
        tooltip: { mode: 'index', intersect: false },
      },
      scales: {
        x: {
          ticks: { maxTicksLimit: 6, color: '#5C6068' },
          grid: { color: '#DAD5CA' },
        },
        y: {
          reverse: true,
          ticks: { color: '#5C6068' },
          grid: { color: '#DAD5CA' },
          title: { display: true, text: 'depth (m)', color: '#5C6068' },
        },
      },
      onClick: (e) => {
        const cx = e.clientX !== undefined ? e.clientX : (e.x !== undefined ? e.x : 0);
        const rect = chart.canvas.getBoundingClientRect();
        const x = cx - rect.left;
        const sx = chart.scales.x;
        const frac = (x - sx.left) / (sx.right - sx.left);
        const idx = Math.max(0, Math.min(labels.length - 1, Math.round(frac * (labels.length - 1))));
        if (labels[idx]) onPick(labels[idx]);
      },
    },
    plugins: [{
      id: 'forecastShade',
      beforeDatasetsDraw(c) {
        if (forecastStart < 0) return;
        const { ctx, chartArea, scales } = c;
        const step = (scales.x.right - scales.x.left) / labels.length;
        const x = scales.x.getPixelForValue(forecastStart) - step / 2;
        ctx.save();
        ctx.fillStyle = 'rgba(168,90,37,0.08)';
        ctx.fillRect(x, chartArea.top, chartArea.right - x, chartArea.bottom - chartArea.top);
        ctx.restore();
      },
    }],
  });

  return {
    update(series) {
      const mean = series.depth;
      const range = series.range90;
      chart.data.datasets[0].data = mean.map((d, i) => (isNaN(d) || isNaN(range[i])) ? null : d + range[i]);
      chart.data.datasets[1].data = mean.map((d, i) => (isNaN(d) || isNaN(range[i])) ? null : d - range[i]);
      chart.data.datasets[2].data = mean;
      chart.update('none');
    },
    setMonth(monthStr) {
      const idx = labels.indexOf(monthStr);
      chart.data.datasets[3].data = labels.map((_, i) => i === idx ? chart.data.datasets[2].data[idx] : null);
      chart.update('none');
    },
  };
}