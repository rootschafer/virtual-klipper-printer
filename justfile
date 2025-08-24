default:
  @just --list --justfile {{justfile()}}

alias r := run
alias c := clean
alias s := stop

build:
    docker compose build --no-cache

stop:
    docker compose down -v

run: stop
    docker compose up -d --build

clean: stop
    docker builder prune -af

clean-run: clean run


### Moonraker requests

server-info:
    curl -s http://127.0.0.1:7125/server/info | jq

endstop-status:
    curl -s http://127.0.0.1:7125/printer/query_endstops/status | jq


printer-objects-list:
    curl -s http://127.0.0.1:7125/printer/objects/list | jq

printer-objects-query:
    curl -s -X POST http://127.0.0.1:7125/printer/objects/query \
        -H "Content-Type: application/json" \
        -d '{"objects": {"gcode_move": null, "toolhead": ["position", "status"], "heaters": null, "header_bed": ["temperature", "target"], "extruder": ["temperature", "target", "power", "can_extrude", "pressure_advance", "smooth_time", "motion_queue"]}}' | jq


### Debugging

set-extruder-temperature:
    curl -s -X POST -H 'Content-Type: application/json' --data '{"script":"SET_HEATER_TEMPERATURE HEATER=extruder TARGET=210"}' http://127.0.0.1:7125/printer/gcode/script

klippy-log lines:
    docker exec -it printer bash -lc 'tail -n {{ lines }} /home/printer/printer_data/logs/klippy.log | cat'
