const el = (id) => document.getElementById(id);
const message = (s) => (el("status").textContent = s);
let code = sessionStorage.room;
async function api(path, options) {
  const r = await fetch("/api/rooms" + path, options);
  if (!r.ok)
    throw Error(
      {
        404: "Invalid or expired room",
        413: "File exceeds 50 MB",
        403: "Only the owner can upload",
      }[r.status] || "Request failed",
    );
  return r.json();
}
function join(value) {
  sessionStorage.room = value;
  location.reload();
}
el("create").onclick = async () => {
  try {
    const r = await api("", { method: "POST" });
    sessionStorage[r.code] = r.owner;
    join(r.code);
  } catch (e) {
    message(e.message);
  }
};
el("join").onsubmit = async (e) => {
  e.preventDefault();
  const c = el("code").value.toLowerCase();
  try {
    await api("/" + c);
    join(c);
  } catch (e) {
    message(e.message);
  }
};
el("leave").onclick = () => {
  sessionStorage.removeItem("room");
  location.reload();
};
el("upload").onsubmit = async (e) => {
  e.preventDefault();
  try {
    message("Uploading…");
    await api("/" + code, {
      method: "POST",
      headers: { "X-Owner": sessionStorage[code] },
      body: new FormData(e.target),
    });
    e.target.reset();
    message("Uploaded");
    refresh();
  } catch (e) {
    message(e.message);
  }
};
async function refresh() {
  try {
    const { files, expires } = await api("/" + code);
    el("expiry").textContent =
      "Access ends at " + new Date(expires * 1000).toLocaleTimeString();
    el("files").replaceChildren();
    if (!files.length) el("files").textContent = "Waiting for files…";
    for (const file of files) {
      const item = document.createElement("article"),
        link = document.createElement("a"),
        text = document.createElement("span");
      item.className = "row";
      text.textContent =
        file.name + " · " + Math.ceil(file.size / 1024) + " KB";
      link.href = "/api/rooms/" + code + "/" + file.id;
      link.textContent = "Download";
      item.append(text, link);
      el("files").append(item);
    }
  } catch (e) {
    message(e.message);
  }
}
if (code) {
  el("home").hidden = true;
  el("room").hidden = false;
  el("key").textContent = code;
  el("owner").hidden = !sessionStorage[code];
  refresh();
  setInterval(refresh, 4000);
}
