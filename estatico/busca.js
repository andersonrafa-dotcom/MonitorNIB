const campo = document.getElementById("busca");
const itens = [...document.querySelectorAll(".lista li")];
const contagem = document.getElementById("contagem");
const simples = (t) => t.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");
const textos = itens.map((li) => simples(li.dataset.texto));

campo.addEventListener("input", () => {
  const termos = simples(campo.value).split(/\s+/).filter(Boolean);
  let achados = 0;
  itens.forEach((li, i) => {
    const mostra = termos.every((t) => textos[i].includes(t));
    li.hidden = !mostra;
    if (mostra) achados += 1;
  });
  contagem.textContent = !termos.length ? ""
    : achados === 0 ? "Nenhuma edição contém esses termos. Tente uma palavra só."
    : achados === 1 ? "1 edição encontrada" : `${achados} edições encontradas`;
});
