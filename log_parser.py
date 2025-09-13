# log_parser.py
# This script reads a log file, parses it, and generates a single, self-contained HTML file.

import re
import json
from collections import defaultdict

def parse_log_line(line):
    pattern = r'(\w+)\[(\d+):(\d+)[^\]]*\]:\s*([\w:]+)\s*([<>D])\s*(.*)'
    match = re.search(pattern, line)
    if match:
        return {
            "process": match.group(1),
            "pid": match.group(2),
            "tid": match.group(3),
            "module": match.group(4).replace('::', '_'),
            "event_type_symbol": match.group(5),
            "message": f"{match.group(4)} {match.group(6).strip()}"
        }
    return None

def get_event_style(symbol):
    if symbol == '<': return 'entry'
    if symbol == '>': return 'exit'
    if symbol == 'D': return 'debug'
    return ''

def generate_diagram_and_data(log_file_path):
    events = []
    event_data = {}
    try:
        with open(log_file_path, 'r') as f:
            for i, line in enumerate(f):
                if not line.strip(): continue
                parsed_data = parse_log_line(line)
                if parsed_data:
                    event_id = f'E{i}'
                    parsed_data['id'] = event_id
                    events.append(parsed_data)
                    # Store all relevant data for the frontend
                    event_data[event_id] = {
                        "logLine": line.strip(),
                        "pid": parsed_data['pid'],
                        "tid": parsed_data['tid']
                    }
    except FileNotFoundError:
        return f"graph TD;\n    A[Error: Log file not found at {log_file_path}];", {}

    if not events:
        return "graph TD;\n    A[No parsable interactions found in log];", {}

    events_by_pid = defaultdict(list)
    for event in events: events_by_pid[event['pid']].append(event)
    events_by_tid = defaultdict(list)
    for event in events: events_by_tid[event['tid']].append(event)

    mermaid_string = "graph TD\n"
    mermaid_string += "    classDef entry fill:#d4edda,stroke:#155724,stroke-width:2px\n"
    mermaid_string += "    classDef exit fill:#f8d7da,stroke:#721c24,stroke-width:2px\n"
    mermaid_string += "    classDef debug fill:#fff3cd,stroke:#856404,stroke-width:2px\n\n"

    for pid, pid_events in events_by_pid.items():
        mermaid_string += f"    subgraph Process {pid}\n"
        for event in pid_events:
            mermaid_string += f'        {event["id"]}("{event["message"]}")\n'
        mermaid_string += "    end\n\n"

    for tid, tid_events in events_by_tid.items():
        sorted_events = sorted(tid_events, key=lambda e: int(e['id'][1:]))
        for i in range(len(sorted_events) - 1):
            mermaid_string += f'    {sorted_events[i]["id"]} --> {sorted_events[i+1]["id"]}\n'
    mermaid_string += "\n"

    for event in events:
        style = get_event_style(event['event_type_symbol'])
        if style:
            mermaid_string += f'    class {event["id"]} {style}\n'

    return mermaid_string, event_data

def main():
    log_file_to_parse = 'logs.txt'
    dummy_log_content = """Jul 24 09:17:47.227775 rcpd[826942:827476:0:0]: rsvp2::Psb      < GetProtectionRestorationRole
Jul 24 09:17:47.227790 rcpd[826942:827476:0:0]: rsvp2::If      D Some debug message
Jul 24 09:17:47.227888 kernel[0:0:0:0]: rts_rsvp_ng_callback < Post-nexthop event
Jul 24 09:17:47.227999 rcpd[826942:827476:0:0]: rsvp2::Psb      > GetNextHop
"""
    with open(log_file_to_parse, "w") as f:
        f.write(dummy_log_content)
    print(f"Created/updated dummy '{log_file_to_parse}' for demonstration.")

    diagram_definition, event_data = generate_diagram_and_data(log_file_to_parse)

    try:
        with open('template.html', 'r') as f:
            template_content = f.read()
    except FileNotFoundError:
        print("Error: template.html not found!")
        return

    final_html = template_content.replace('%%DIAGRAM_DATA%%', diagram_definition)
    final_html = final_html.replace('%%EVENT_DATA%%', json.dumps(event_data))

    with open("index.html", "w") as f:
        f.write(final_html)
    
    print(f"Successfully generated final 'index.html'.")

if __name__ == "__main__":
    main()