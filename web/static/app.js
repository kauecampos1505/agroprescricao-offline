/* AgroPrescrição Offline — interface web (Leaflet + API local). */
(function () {
  "use strict";

  var mapa = L.map("mapa").setView([-12.2558, -38.9658], 15);
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 19,
    attribution: "&copy; OpenStreetMap contributors",
  }).addTo(mapa);

  var camadasDesenhadas = new L.FeatureGroup();
  mapa.addLayer(camadasDesenhadas);
  var camadaZonas = null;
  var poligonoAtual = null;

  var controleDesenho = new L.Control.Draw({
    edit: { featureGroup: camadasDesenhadas },
    draw: {
      polygon: { allowIntersection: false, showArea: true },
      polyline: false,
      rectangle: false,
      circle: false,
      marker: false,
      circlemarker: false,
    },
  });
  mapa.addControl(controleDesenho);

  var el = function (id) { return document.getElementById(id); };
  var statusEl = el("status");

  function formatar(n, casas) {
    return Number(n).toLocaleString("pt-BR", {
      minimumFractionDigits: casas,
      maximumFractionDigits: casas,
    });
  }

  function parametros() {
    return {
      dose_referencia_l_ha: parseFloat(el("dose").value) || 100,
      preco_litro: parseFloat(el("preco").value) || 0,
      largura_faixa_m: parseFloat(el("faixa").value) || 5,
      altitude_m: parseFloat(el("altitude").value) || 3,
      velocidade_ms: parseFloat(el("velocidade").value) || 5,
      n_zonas: 3,
    };
  }

  function mostrarAnalise(dados) {
    el("resultados").hidden = false;
    el("area").textContent = formatar(dados.campo.area_ha, 2) + " ha";
    el("ndvi").textContent = formatar(dados.ndvi.media, 3);
    el("volume").textContent =
      formatar(dados.prescricao_resumo.volume_total_litros, 1) + " L";
    var eco = dados.economia;
    el("economia").textContent =
      formatar(eco.economia_litros, 1) + " L · R$ " +
      formatar(eco.economia_reais, 2) + " (" + formatar(eco.economia_percentual, 1) + "%)";
    el("missao").textContent =
      dados.missao.waypoints + " waypoints · ~" +
      formatar(dados.missao.tempo_estimado_min, 1) + " min";

    var corpo = document.querySelector("#tabela-prescricao tbody");
    corpo.innerHTML = "";
    dados.prescricao.forEach(function (linha) {
      var tr = document.createElement("tr");
      tr.innerHTML =
        "<td>Zona " + linha.zona + "</td>" +
        "<td>" + formatar(linha.area_ha, 2) + "</td>" +
        "<td>" + formatar(linha.ndvi_medio, 3) + "</td>" +
        "<td>" + formatar(linha.fator, 2) + "x</td>" +
        "<td>" + formatar(linha.dose_l_ha, 1) + "</td>" +
        "<td>" + formatar(linha.volume_litros, 1) + "</td>" +
        "<td>" + formatar(linha.custo, 2) + "</td>";
      corpo.appendChild(tr);
    });

    if (camadaZonas) mapa.removeLayer(camadaZonas);
    camadaZonas = L.geoJSON(dados.zonas_geojson, {
      style: function (f) {
        return { color: "#333", weight: 0.5, fillColor: f.properties.cor, fillOpacity: 0.75 };
      },
    }).addTo(mapa);
    mapa.fitBounds(camadaZonas.getBounds());
    statusEl.textContent =
      "Origem dos dados: " + dados.campo.origem + ". " +
      "Valores de demonstração — valide a prescrição com um agrônomo antes de aplicar.";
  }

  function carregarDemo() {
    statusEl.textContent = "Carregando talhão de demonstração…";
    fetch("/api/demo")
      .then(function (r) { return r.json(); })
      .then(function (dados) {
        poligonoAtual = dados.campo.poligono;
        camadasDesenhadas.clearLayers();
        L.polygon(
          poligonoAtual.map(function (p) { return [p[1], p[0]]; }),
          { color: "#14532d", weight: 2, fill: false }
        ).addTo(camadasDesenhadas);
        mostrarAnalise(dados);
      })
      .catch(function () {
        statusEl.textContent = "Não foi possível carregar a demonstração. Verifique se o servidor está rodando.";
      });
  }

  function analisarPoligono() {
    if (!poligonoAtual) return;
    var corpo = Object.assign({ poligono: poligonoAtual }, parametros());
    statusEl.textContent = "Calculando prescrição…";
    fetch("/api/analisar", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(corpo),
    })
      .then(function (r) { return r.json(); })
      .then(mostrarAnalise)
      .catch(function () {
        statusEl.textContent = "Erro ao calcular a prescrição.";
      });
  }

  mapa.on(L.Draw.Event.CREATED, function (evento) {
    var camada = evento.layer;
    camadasDesenhadas.clearLayers();
    camadasDesenhadas.addLayer(camada);
    var anel = camada.getLatLngs()[0];
    poligonoAtual = anel.map(function (p) { return [p.lng, p.lat]; });
    analisarPoligono();
  });

  el("btn-demo").addEventListener("click", carregarDemo);
  el("btn-limpar").addEventListener("click", function () {
    camadasDesenhadas.clearLayers();
    if (camadaZonas) mapa.removeLayer(camadaZonas);
    poligonoAtual = null;
    el("resultados").hidden = true;
    statusEl.textContent = "Desenhe um talhão ou carregue a demonstração para começar.";
  });
  el("form-parametros").addEventListener("submit", function (evento) {
    evento.preventDefault();
    if (poligonoAtual) analisarPoligono();
    else statusEl.textContent = "Primeiro desenhe um talhão ou carregue a demonstração.";
  });

  carregarDemo();
})();
