build:
    # docker compose up -d --build
    docker compose build --no-cache

run:
    docker compose up -d --build

stop:
    docker compose down -v

clean:
    docker compose down -v
    docker builder prune -af

clean-build:
    # docker compose down -v
    # docker compose build --no-cache
    # docker compose up -d
    docker compose down -v
    docker builder prune -af     # nuke caches to be safe
    docker compose build --no-cache
    docker compose up -d

server-info:
    curl -s http://127.0.0.1:7125/server/info | jq

endstop-status:
    curl -s http://127.0.0.1:7125/printer/query_endstops/status | jq


printer-objects-list:
    curl -s http://127.0.0.1:7125/printer/objects/list | jq


printer-objects-query:
    # Make a request of this form:
    #
    # POST /printer/objects/query
    # Content-Type: application/json
    #
    # {
    #     "objects": {
    #         "gcode_move": null,
    #         "toolhead": ["position", "status"]
    #     }
    # }
    curl -s -X POST http://127.0.0.1:7125/printer/objects/query \
        -H "Content-Type: application/json" \
        -d '{"objects": {"gcode_move": null, "toolhead": ["position", "status"], "heaters": null, "header_bed": ["temperature", "target"], "extruder": ["temperature", "target", "power", "can_extrude", "pressure_advance", "smooth_time", "motion_queue"]}}' | jq
