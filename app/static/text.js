// Every visible text, in Spanish and English.
export const T = {
  es: {
    name: "Asistente de documentos", other: "English",
    h1: "Preguntale al manual y mirá la página de donde sale la respuesta",
    intro: "Subí un PDF propio o usá los cinco documentos de muestra. El asistente responde solo con lo que está escrito, marca la línea exacta y avisa cuando el dato no está.",
    enterPlant: "Entrar como personal de planta", enterHr: "Entrar como Recursos Humanos",
    noPass: "Sin registro ni contraseña. Lo que subas lo ves solo vos y se borra a las 24 horas. Para responder, la pregunta y los pasajes encontrados se envían a Claude, de Anthropic. No subas documentos confidenciales a esta demo.",
    sample: "Prensa PH-200. Códigos de falla", code: "Código", todo: "Qué hacer",
    e17: "Parar 30 minutos y limpiar el radiador", e23: "Limpiar los lentes y alinear el soporte", e31: "No usar la prensa",
    sq: "Me aparece E17, ¿qué hago?", sa: "Pará la prensa 30 minutos y limpiá el radiador.", sp: "Manual de la prensa, página 4",
    ask: "Preguntar", test: "Prueba", log: "Registro", how: "Cómo funciona", role: "Estás viendo como", planta: "Planta", rrhh: "Recursos Humanos",
    docs: "Documentos", drop: "Subir un PDF", dropNote: "Hasta 10 MB y 60 páginas", priv: "Solo para mi rol",
    pages: n => n === 1 ? "1 página" : `${n} páginas`, scanned: n => n === 1 ? "1 escaneada" : `${n} escaneadas`,
    queued: "En espera", reading: (a, b) => `Leyendo página ${a + 1} de ${b}`, indexing: (a, b) => `Preparando la búsqueda, ${a + 1} de ${b}`,
    remove: "Quitar", only: "Buscar solo en", all: "Buscar en todos",
    hello: "¿Qué querés saber?", helloNote: { planta: "Con el rol Planta no se ve la escala salarial. Preguntá por un sueldo y después cambiá a Recursos Humanos para comparar.", rrhh: "Con este rol también se busca en la escala salarial, que Planta no puede ver." },
    tries: { planta: ["Me aparece E17 en el tablero, ¿qué hago?", "El compresor se apagó solo. ¿Cuánto espero para reiniciarlo?", "Se volcó aceite en el piso, ¿lo limpio con agua?", "¿Cuánto gana un supervisor de turno?"],
             rrhh: ["¿Cuánto gana un supervisor de turno?", "Entré hace 7 años, ¿cuántos días de vacaciones me tocan?", "¿Cuándo se pierde el presentismo?", "¿Cuántos días de licencia por paternidad hay?"] },
    ph: "Escribí tu pregunta", send: "Preguntar", wait: "Buscando en los documentos",
    none: "No encontré ese dato en los documentos que podés ver.", noneNote: "Revisé los pasajes más cercanos y ninguno lo responde. Prefiero decirlo antes que adivinar.",
    excerpt: "La redacción con IA no está activa ahora. Este es el pasaje más cercano, tal como está escrito:",
    page: "página", good: "Me sirvió", bad: "No me sirvió", behind: "Ver cómo llegó a la respuesta",
    tSearch: (n, ms) => `Buscó en ${n} pasajes que tu rol puede ver, en ${ms} ms.`,
    tWords: w => w ? `Palabras que encontró: ${w}.` : "Ninguna palabra coincidió. La búsqueda fue solo por significado.",
    tAi: (m, i, o, usd, s) => `${m} leyó los pasajes de abajo y escribió la respuesta en ${s} s. Usó ${i} tokens de entrada y ${o} de salida, unos USD ${usd}.`,
    tNoAi: "No se usó un modelo de IA para redactar.",
    tCols: ["Pasaje", "Por significado", "Por palabras"],
    viewEmpty: "Tocá una fuente y acá se abre la página, con la línea marcada.", prev: "Anterior", next: "Siguiente", close: "Cerrar", of: "de",
    testH: "Prueba de aceptación", testP: "Son 20 preguntas con la respuesta correcta anotada de antemano. Cuatro no tienen respuesta en los documentos, y ahí lo correcto es decir que no está. En un piloto, esta lista se arma con el cliente la primera semana y define cuándo el trabajo está aprobado.",
    runAll: "Correr las 20 preguntas", running: n => `Corriendo ${n} de 20`, needAi: "Para correr la prueba tiene que estar activa la redacción con IA.",
    cols: ["Pregunta", "Se espera", "Resultado"], refuse: "Decir que no está", pass: "Correcta", fail: "Incorrecta", asRole: "como",
    logH: "Registro de preguntas", logP: "Cada pregunta guarda qué se buscó, cuánto tardó, cuánto costó y si sirvió. Acá ves solo las tuyas.", logEmpty: "Todavía no hiciste preguntas.",
    lCols: ["Pregunta", "Resultado", "Tiempo", "Costo"], answered: "Respondida", notThere: "No está", passage: "Pasaje",
    howH: "Cómo está armado",
    howP: "Esta demo es un servicio completo que corre en un servidor, no una maqueta. Los documentos de muestra son de una empresa inventada.",
    flow: [["Leer el PDF", "Se extrae el texto con su lugar en la página. Las tablas conservan sus columnas. Si una página es una foto, se lee con OCR."],
      ["Cortar en pasajes", "Cada pasaje respeta los títulos y no cruza de página, así la cita siempre apunta a un lugar exacto."],
      ["Guardar", "PostgreSQL con pgvector guarda el texto, su vector, la página y los roles que pueden verlo."],
      ["Buscar", "Se combinan dos búsquedas: por significado, que entiende sinónimos y otros idiomas, y por palabras exactas, para códigos como E17. El permiso es parte de la consulta: un pasaje que tu rol no puede ver nunca sale de la base."],
      ["Responder", "Claude recibe solo los pasajes encontrados y tiene que citar cada dato. Si la respuesta no cita nada, no se muestra."],
      ["Medir", "Cada pregunta queda registrada con tiempo, costo y opinión. La prueba de aceptación se puede repetir después de cada cambio."]],
    cmpH: "Qué cambia en un piloto", cmpP: "La demo corre en un servidor gratuito y chico. Para un cliente real cambiaríamos esto:",
    cmpCols: ["Parte", "En esta demo", "En el piloto"],
    cmp: [["Lectura de PDF", "PDFium y Tesseract, livianos", "Docling, mejor con tablas complejas y columnas"],
      ["Orden de resultados", "Fusión de las dos búsquedas", "Se suma un reranker que relee cada pasaje"],
      ["Modelo de IA", "Claude", "OpenAI, Claude o uno propio. El cambio es en un solo archivo"],
      ["Registro", "Tabla propia", "Langfuse, con paneles y comparación de versiones"],
      ["Conversación", "Cada pregunta es independiente", "Entiende repreguntas sobre lo anterior"],
      ["Ingreso", "Dos roles de prueba", "Los usuarios y permisos de la empresa"]],
    api: "Ver la API",
    err: { not_pdf: "Ese archivo no es un PDF.", password: "El PDF tiene contraseña. Sacásela y volvé a subirlo.", damaged: "No se pudo abrir el PDF. Puede estar dañado.", no_text: "No se encontró texto para leer.", ocr_failed: "No se pudo leer el escaneo.", too_many_pages: "El PDF tiene más de 60 páginas.", too_big: "El PDF pesa más de 10 MB.", too_many_documents: "Ya tenés 5 PDF. Quitá uno para subir otro.", too_many: "Hiciste muchos pedidos seguidos. Probá de nuevo en un rato.", internal: "Algo falló al leer este PDF.", other: "Algo falló. Probá de nuevo." },
  },
  en: {
    name: "Document assistant", other: "Español",
    h1: "Ask the manual, and see the page the answer comes from",
    intro: "Upload your own PDF or use the five sample documents. The assistant answers only from what is written, marks the exact line, and tells you when the answer is not there.",
    enterPlant: "Enter as plant staff", enterHr: "Enter as Human Resources",
    noPass: "No sign-up, no password. Only you can see what you upload, and it is deleted after 24 hours. To answer, your question and the passages found are sent to Claude, by Anthropic. Do not upload confidential documents to this demo.",
    sample: "PH-200 press. Fault codes", code: "Code", todo: "What to do",
    e17: "Stop for 30 minutes and clean the radiator", e23: "Clean the lenses and align the bracket", e31: "Do not use the press",
    sq: "I'm getting E17, what do I do?", sa: "Stop the press for 30 minutes and clean the radiator.", sp: "Press manual, page 4",
    ask: "Ask", test: "Test", log: "Log", how: "How it works", role: "You are viewing as", planta: "Plant", rrhh: "Human Resources",
    docs: "Documents", drop: "Upload a PDF", dropNote: "Up to 10 MB and 60 pages", priv: "Only for my role",
    pages: n => n === 1 ? "1 page" : `${n} pages`, scanned: n => `${n} scanned`,
    queued: "Waiting", reading: (a, b) => `Reading page ${a + 1} of ${b}`, indexing: (a, b) => `Preparing search, ${a + 1} of ${b}`,
    remove: "Remove", only: "Search only in", all: "Search all",
    hello: "What do you want to know?", helloNote: { planta: "The Plant role cannot see the salary scale. Ask about a salary, then switch to Human Resources to compare.", rrhh: "This role also searches the salary scale, which Plant cannot see." },
    tries: { planta: ["The panel shows E17, what do I do?", "The compressor stopped by itself. How long do I wait to restart it?", "Oil spilled on the floor. Can I clean it with water?", "How much does a shift supervisor earn?"],
             rrhh: ["How much does a shift supervisor earn?", "I joined 7 years ago. How many vacation days do I get?", "When do you lose the attendance bonus?", "How many days of paternity leave are there?"] },
    ph: "Type your question", send: "Ask", wait: "Searching the documents",
    none: "I could not find that in the documents you can see.", noneNote: "I checked the closest passages and none of them answers it. I would rather say so than guess.",
    excerpt: "AI writing is not active right now. This is the closest passage, exactly as written:",
    page: "page", good: "Helpful", bad: "Not helpful", behind: "See how it got here",
    tSearch: (n, ms) => `Searched ${n} passages your role can see, in ${ms} ms.`,
    tWords: w => w ? `Words it matched: ${w}.` : "No words matched. The search was by meaning only.",
    tAi: (m, i, o, usd, s) => `${m} read the passages below and wrote the answer in ${s} s. It used ${i} input and ${o} output tokens, about USD ${usd}.`,
    tNoAi: "No AI model was used to write this.",
    tCols: ["Passage", "By meaning", "By words"],
    viewEmpty: "Pick a source and its page opens here, with the line marked.", prev: "Previous", next: "Next", close: "Close", of: "of",
    testH: "Acceptance test", testP: "These are 20 questions with the right answer written down in advance. Four have no answer in the documents, and there the right reply is to say so. In a pilot, this list is written with the client in the first week and decides when the work is accepted.",
    runAll: "Run the 20 questions", running: n => `Running ${n} of 20`, needAi: "AI writing has to be active to run the test.",
    cols: ["Question", "Expected", "Result"], refuse: "Say it is not there", pass: "Correct", fail: "Wrong", asRole: "as",
    logH: "Question log", logP: "Each question keeps what was searched, how long it took, what it cost and whether it helped. You only see your own.", logEmpty: "You have not asked anything yet.",
    lCols: ["Question", "Result", "Time", "Cost"], answered: "Answered", notThere: "Not there", passage: "Passage",
    howH: "How it is built",
    howP: "This demo is a complete service running on a server, not a mock-up. The sample documents belong to an invented company.",
    flow: [["Read the PDF", "Text is extracted with its place on the page. Tables keep their columns. If a page is a picture, it is read with OCR."],
      ["Cut into passages", "Each passage follows the headings and never crosses a page, so a citation always points to one exact place."],
      ["Store", "PostgreSQL with pgvector keeps the text, its vector, the page and the roles that may see it."],
      ["Search", "Two searches are combined: by meaning, which handles synonyms and other languages, and by exact words, for codes such as E17. Permission is part of the query: a passage your role may not see never leaves the database."],
      ["Answer", "Claude receives only the passages found and has to cite every fact. An answer that cites nothing is not shown."],
      ["Measure", "Each question is logged with time, cost and feedback. The acceptance test can be run again after every change."]],
    cmpH: "What changes in a pilot", cmpP: "The demo runs on a small free server. For a real client we would change this:",
    cmpCols: ["Part", "In this demo", "In the pilot"],
    cmp: [["Reading PDFs", "PDFium and Tesseract, lightweight", "Docling, better with complex tables and columns"],
      ["Ranking", "The two searches are merged", "A reranker is added that rereads each passage"],
      ["AI model", "Claude", "OpenAI, Claude or a self-hosted one. The change is in one file"],
      ["Logging", "Our own table", "Langfuse, with dashboards and version comparison"],
      ["Conversation", "Each question stands alone", "Follows up on earlier questions"],
      ["Sign-in", "Two test roles", "The company's own users and permissions"]],
    api: "See the API",
    err: { not_pdf: "That file is not a PDF.", password: "The PDF has a password. Remove it and upload again.", damaged: "The PDF could not be opened. It may be damaged.", no_text: "No readable text was found.", ocr_failed: "The scan could not be read.", too_many_pages: "The PDF has more than 60 pages.", too_big: "The PDF is larger than 10 MB.", too_many_documents: "You already have 5 PDFs. Remove one to upload another.", too_many: "Too many requests in a row. Try again in a while.", internal: "Something failed while reading this PDF.", other: "Something failed. Please try again." },
  },
};

let saved = null;
try { saved = localStorage.getItem("lang"); } catch { /* storage may be blocked */ }
const asked = new URLSearchParams(location.search).get("lang");
export const lang = ["es", "en"].includes(asked) ? asked : saved || "es";
export const t = T[lang];

export function el(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else if (key in node && key !== "role") node[key] = value;
    else node.setAttribute(key, value);
  }
  node.append(...children.flat().filter(c => c !== null && c !== undefined));
  return node;
}

export async function api(path, options = {}) {
  if (options.json) Object.assign(options, { method: options.method || "POST", body: JSON.stringify(options.json), headers: { "Content-Type": "application/json" } });
  const reply = await fetch(`/api/${path}`, options);
  if (reply.status === 401 && path !== "session") location.href = "/";
  if (!reply.ok) {
    const detail = (await reply.json().catch(() => ({}))).detail;
    throw new Error(t.err[detail] || t.err.other);
  }
  return reply.status === 204 ? null : reply.json();
}

document.documentElement.lang = lang;
for (const node of document.querySelectorAll("[data-t]")) node.textContent = t[node.dataset.t];
for (const button of document.querySelectorAll(".lang")) {
  button.textContent = t.other;
  button.lang = lang === "es" ? "en" : "es";
  button.addEventListener("click", () => {
    const next = lang === "es" ? "en" : "es";
    try { localStorage.setItem("lang", next); } catch { /* the address carries it */ }
    const url = new URL(location.href);
    url.searchParams.set("lang", next);
    location.href = url;
  });
}
