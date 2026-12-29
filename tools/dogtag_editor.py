"""The dog tag editor: a page on this PC to choose the English for every name plate.

  py -3.12 tools/dogtag_editor.py --game-dir "D:\\WeGameApps\\逆战\\TGame"        (dogtag-editor.bat does this)

It shows each plate as the game has it, as Assault Fire PH has it, and as it will look, and saves the choices
to dog-tags.json in the translation's data folder.  update.bat applies them.  Both games are only read.
Only this PC can open the page (http://127.0.0.1:8766/); press Ctrl+C in the window to stop it.
"""
import argparse
import http.server
import json
import sys
import threading
import urllib.parse
import webbrowser
from functools import partial
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dogtags  # noqa: E402
import loading_preview  # noqa: E402
import name_plates  # noqa: E402
import nzqq_tr as tr  # noqa: E402
import ue3_texture  # noqa: E402
import ui_install  # noqa: E402

PORT = 8766


class Editor:
    def __init__(self, game_raw, ph_dir, settings_file=None):
        self.settings_file = settings_file
        self.game = dogtags.Plates(game_raw)
        package = dogtags.ph_package(ph_dir)
        self.ph_dir = str(ph_dir) if package else ""
        self.ph = dogtags.Plates(package.read_bytes()) if package else None
        self.lock = threading.Lock()
        self._matched = {}

    def matched(self, card):
        if card not in self._matched:
            english = self.ph.plate(card) if self.ph else None
            self._matched[card] = english is not None and dogtags.same_art(self.game.plate(card), english)
        return self._matched[card]

    def state(self):
        saved = dogtags.load_settings(self.settings_file)
        titles = name_plates.table()["plates"]
        plates = []
        for card in sorted(self.game.exports):
            english = self.ph is not None and card in self.ph.exports
            matched = self.matched(card) if english else False
            default = dogtags.default_choice(card, matched)
            chosen = (saved or {"tags": {}})["tags"].get(str(card))
            plates.append({"id": card, "ph": english, "same": matched, "title": titles.get(str(card), ""),
                           "default": default, "choice": chosen or default, "changed": bool(chosen)})
        return {"plates": plates, "saved": saved is not None, "ph": self.ph_dir,
                "left": (saved or {}).get("left", dogtags.LEFT)}

    def picture(self, which, card):
        plates = self.game if which == "game" else self.ph
        if plates is None or card not in plates.exports:
            return None
        p = plates.plate(card)
        return ue3_texture.png_bytes(p["w"], p["h"], p["rgba"])

    def preview(self, card, choice, left=dogtags.LEFT):
        if card not in self.game.exports:
            return None
        game = self.game.plate(card)
        english = self.ph.plate(card) if self.ph and card in self.ph.exports else None
        chosen = dogtags.clean({"tags": {str(card): choice}})["tags"].get(str(card), {"mode": "off"})
        rgba = dogtags.render(card, chosen, game, english, dogtags.clean({"left": left})["left"])
        return ue3_texture.png_bytes(game["w"], game["h"], game["rgba"] if rgba is None else rgba)

    def save(self, body):
        """Keep only the choices that differ from the default, so later defaults still reach the other plates."""
        sent = dogtags.clean({"tags": body.get("tags"), "left": body.get("left")})
        kept = {}
        for card, choice in sent["tags"].items():
            if int(card) not in self.game.exports:
                continue
            dogtags.drop_default_left(int(card), choice, sent["left"])
            if choice != dogtags.default_choice(int(card), self.matched(int(card))):
                kept[card] = choice
        return dogtags.save_settings({"ph": self.ph_dir, "left": sent["left"], "tags": kept}, self.settings_file)


class Handler(http.server.BaseHTTPRequestHandler):
    def __init__(self, editor, port, *args, **kwargs):
        self.editor, self.port = editor, port
        super().__init__(*args, **kwargs)

    def log_message(self, *args):
        pass

    def ours(self):
        """Only this page on this PC: another web site must not reach the editor through the browser."""
        return self.headers.get("Host", "") in ("127.0.0.1:%d" % self.port, "localhost:%d" % self.port)

    def send(self, data, kind, code=200):
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if not self.ours():
            return self.send(b"no", "text/plain", 403)
        url = urllib.parse.urlsplit(self.path)
        query = dict(urllib.parse.parse_qsl(url.query))
        try:
            if url.path == "/":
                return self.send(PAGE.encode("utf-8"), "text/html; charset=utf-8")
            with self.editor.lock:
                if url.path == "/state":
                    return self.send(json.dumps(self.editor.state()).encode(), "application/json")
                data = None
                if url.path in ("/game", "/ph"):
                    data = self.editor.picture(url.path[1:], int(query["id"]))
                elif url.path == "/preview":
                    choice = {k: v for k, v in query.items() if k in ("mode", "text")}
                    choice.update({k: float(query[k]) for k in dogtags.NUMBERS if query.get(k)})
                    data = self.editor.preview(int(query["id"]), choice, float(query.get("left") or dogtags.LEFT))
            if data is None:
                return self.send(b"not found", "text/plain", 404)
            return self.send(data, "image/png")
        except Exception as e:  # noqa: BLE001 - shown in the browser, the editor keeps running
            return self.send(str(e)[:200].encode(), "text/plain", 500)

    def do_POST(self):
        # a custom header cannot be sent by another site's form or script without this server's permission
        if not self.ours() or self.headers.get("X-Dogtags") != "1" or self.path != "/save":
            return self.send(b"no", "text/plain", 403)
        try:
            length = int(self.headers.get("Content-Length", 0))
            if not 0 < length <= 1_000_000:
                raise ValueError("bad request size")
            body = json.loads(self.rfile.read(length))
            with self.editor.lock:
                path = self.editor.save(body)
            return self.send(json.dumps({"path": str(path)}).encode(), "application/json")
        except Exception as e:  # noqa: BLE001
            return self.send(str(e)[:200].encode(), "text/plain", 500)


PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>Ni Zhan dog tag editor</title>
<style>
body{background:#1b1d22;color:#e6e6e6;font:14px system-ui,sans-serif;margin:0 16px 40px}
h1{font-size:20px;margin:12px 0 4px}.note{color:#9aa0a6;margin:0 0 8px}
.bar{position:sticky;top:0;background:#1b1d22;padding:8px 0;border-bottom:1px solid #333;display:flex;gap:10px;
flex-wrap:wrap;align-items:center;z-index:1}
input,select,button{background:#2a2d34;color:#eee;border:1px solid #444;padding:5px 8px;font:inherit}
button{cursor:pointer}button.go{background:#2d6cdf;border-color:#2d6cdf}
.tag{border-bottom:1px solid #333;padding:10px 0}.pics{display:flex;gap:14px;flex-wrap:wrap}
.pic div{color:#9aa0a6;font-size:12px;margin-bottom:3px}img{display:block;width:384px;height:96px;background:#000}
.row{display:flex;gap:10px;flex-wrap:wrap;align-items:center;margin-top:6px}
.num{width:64px}.words{width:260px}.warn{color:#f2c46d}
</style></head><body>
<h1>Dog tag editor</h1>
<p class="note" id="about">Loading the plates ...</p>
<div class="bar">
<input id="q" placeholder="Search by number or words">
<select id="f"><option value="all">All plates</option><option value="ph">With an Assault Fire PH plate</option>
<option value="noph">Without one</option><option value="changed">Changed by me</option></select>
<button id="prev">Previous</button><span id="where"></span><button id="next">Next</button>
<label>Left, all plates <input type="number" id="left" class="num" min="0" max="160"></label>
<button class="go" id="save">Save</button><span id="status"></span>
</div>
<div id="list"></div>
<script>
var plates=[],page=0,PER=30,hasPh=false,dirty=false,left=6,leftTimer;
function $(i){return document.getElementById(i)}
function el(tag,attrs,kids){var e=document.createElement(tag);for(var k in attrs||{})e[k]=attrs[k];
  (kids||[]).forEach(function(c){e.appendChild(c)});return e}
function src(p){var c=p.choice,q='/preview?id='+p.id+'&mode='+c.mode+'&left='+left;
  ['text','size','x','y'].forEach(function(k){if(c[k]!==undefined&&c[k]!=='')q+='&'+k+'='+encodeURIComponent(c[k])});
  return q}
function shown(){var q=$('q').value.toLowerCase(),f=$('f').value;
  return plates.filter(function(p){
    if(f=='ph'&&!p.same)return false;if(f=='noph'&&p.same)return false;if(f=='changed'&&!p.changed)return false;
    return !q||(p.id+' '+p.title+' '+(p.choice.text||'')).toLowerCase().indexOf(q)>=0})}
function pic(label,url){var i=el('img',{loading:'lazy',src:url,alt:label});
  return [el('div',{className:'pic'},[el('div',{textContent:label}),i]),i]}
function draw(p){
  var after=pic('In game',src(p)),pics=[pic('Now (Chinese)','/game?id='+p.id)[0]];
  if(p.ph)pics.push(pic(p.same?'Assault Fire PH':'Assault Fire PH (different picture)','/ph?id='+p.id)[0]);
  pics.push(after[0]);
  var mode=el('select'),timer;
  [['ph','Use the PH plate'],['text','Add small English under it'],['off','Leave it in Chinese']].forEach(function(o){
    if(o[0]=='ph'&&!p.ph)return;mode.appendChild(el('option',{value:o[0],textContent:o[1]}))});
  mode.value=p.choice.mode;
  var words=el('input',{className:'words',placeholder:'Words ( | starts a second line)',
    value:p.choice.text||p.title});
  var row=el('div',{className:'row'},[el('b',{textContent:p.id}),mode,words]),extra=[words];
  var nums={};
  [['size','Size'],['x','Left'],['y','Height']].forEach(function(n){
    var i=el('input',{type:'number',className:'num',min:0,max:256,placeholder:'auto',
      value:p.choice[n[0]]===undefined?'':p.choice[n[0]]});
    var l=el('label',{textContent:n[1]+' '},[i]);nums[n[0]]=i;extra.push(l);row.appendChild(l)});
  var reset=el('button',{textContent:'Reset'});row.appendChild(reset);
  function show(){extra.forEach(function(e){e.style.display=mode.value=='text'?'':'none'})}
  function change(){
    var c={mode:mode.value};
    if(c.mode=='text'){c.text=words.value;for(var k in nums)if(nums[k].value!=='')c[k]=Number(nums[k].value)}
    p.choice=c;p.changed=true;dirty=true;$('status').textContent='Not saved yet';show();
    clearTimeout(timer);timer=setTimeout(function(){after[1].src=src(p)},300)}
  mode.onchange=change;words.oninput=change;for(var k in nums)nums[k].oninput=change;
  reset.onclick=function(){p.choice=JSON.parse(JSON.stringify(p.def));p.changed=false;dirty=true;
    $('status').textContent='Not saved yet';render()};
  show();
  return el('div',{className:'tag'},[el('div',{className:'pics'},pics),row])}
function render(){
  var list=shown(),pages=Math.max(1,Math.ceil(list.length/PER));page=Math.min(Math.max(page,0),pages-1);
  $('list').textContent='';list.slice(page*PER,(page+1)*PER).forEach(function(p){$('list').appendChild(draw(p))});
  $('where').textContent=(page+1)+' / '+pages+' ('+list.length+' plates)'}
$('q').oninput=function(){page=0;render()};$('f').onchange=function(){page=0;render()};
$('prev').onclick=function(){page--;render();scrollTo(0,0)};$('next').onclick=function(){page++;render();scrollTo(0,0)};
$('left').oninput=function(){var v=$('left').value;left=v===''?6:Math.min(160,Math.max(0,Number(v)));
  dirty=true;$('status').textContent='Not saved yet';clearTimeout(leftTimer);leftTimer=setTimeout(render,300)};
$('save').onclick=function(){
  var tags={};plates.forEach(function(p){if(p.changed)tags[p.id]=p.choice});
  $('status').textContent='Saving ...';
  fetch('/save',{method:'POST',headers:{'X-Dogtags':'1','Content-Type':'application/json'},
    body:JSON.stringify({tags:tags,left:left})}).then(function(r){if(!r.ok)throw new Error();dirty=false;
    $('status').textContent='Saved. Close the game and run update.bat to put them in.'})
  .catch(function(){$('status').textContent='Not saved. Is the editor window still open?'})};
onbeforeunload=function(e){if(dirty){e.preventDefault();e.returnValue=''}};
fetch('/state').then(function(r){return r.json()}).then(function(s){
  plates=s.plates;plates.forEach(function(p){p.def=p['default']});hasPh=!!s.ph;
  left=s.left;$('left').value=left;
  var n=plates.filter(function(p){return p.same}).length;
  $('about').textContent=plates.length+' plates. '+(hasPh?n+' have the same picture in Assault Fire PH and use its English plate unless you change them.'
    :'Assault Fire PH was not found, so only your own words can be used.')+' Every other plate gets its English name small under the Chinese title, which stays as it is.'+' "Left, all plates" moves that English on every plate; a plate with its own Left keeps it.'+' Nothing reaches the game until you press Save and run update.bat.';
  if(!s.saved)$('status').textContent='Press Save to keep these choices';
  render()});
</script></body></html>
"""


def serve(editor, port=PORT, open_browser=True):
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", port), partial(Handler, editor, port))
    url = "http://127.0.0.1:%d/" % port
    print("Open %s in your browser. Press Ctrl+C here to stop." % url, flush=True)
    if open_browser:
        webbrowser.open(url)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--game-dir", type=Path, required=True, help="the client's TGame folder (only read)")
    p.add_argument("--ph-dir", default="", help="the Assault Fire PH folder (only read)")
    p.add_argument("--version", default="v155")
    p.add_argument("--port", type=int, default=PORT)
    p.add_argument("--no-browser", action="store_true")
    a = p.parse_args(argv)
    try:
        import PIL  # noqa: F401
    except ImportError:
        print("Pillow is not installed. Run: py -3.12 -m pip install pillow")
        return 1
    import player_install
    game = a.game_dir.resolve()
    ref = tr.load(ui_install.manifest_path(a.version))["files"][dogtags.PACKAGE]
    backup = player_install.data_root().resolve() / "backups" / "UI"
    raw, _source = loading_preview.original_bytes(game, dogtags.PACKAGE, ref["sha256"], backup)
    if raw is None:
        print("ERROR: the game's name plate file is not the version this translation knows.")
        return 1
    saved = dogtags.load_settings() or {}
    ph = a.ph_dir or dogtags.find_ph(saved.get("ph", ""))
    if not dogtags.ph_package(ph):
        ph = input("Path of your Assault Fire PH folder (or press Enter to go without it): ").strip().strip('"')
    ui_install.use_oodle(game)
    editor = Editor(raw, ph)
    if not editor.ph:
        print("Assault Fire PH was not found; only your own words can be used.")
    print("Reading %d plates ..." % len(editor.game.exports), flush=True)
    serve(editor, a.port, not a.no_browser)
    return 0


if __name__ == "__main__":
    sys.exit(main())
