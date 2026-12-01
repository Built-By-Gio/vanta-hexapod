"""model.json -> model_json.h, so the camera board serves the model with the phone page."""
import json

m = json.load(open("model.json"))
for layer in m["layers"]:
    layer[0] = [[round(v, 5) for v in row] for row in layer[0]]
    layer[1] = [round(v, 5) for v in layer[1]]
m["mu"] = [round(v, 5) for v in m["mu"]]
m["sd"] = [round(v, 5) for v in m["sd"]]
txt = json.dumps(m, separators=(",", ":"))
with open("../vanta_cam/model_json.h", "w") as f:
    f.write("// made by train/make_header.py from model.json\n")
    f.write('const char MODEL_JSON[] PROGMEM = R"rawjson(' + txt + ')rawjson";\n')
print("wrote ../vanta_cam/model_json.h,", len(txt), "bytes")
