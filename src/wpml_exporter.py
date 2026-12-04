import time
import zipfile
from pathlib import Path
from xml.dom import minidom
import xml.etree.ElementTree as ET

from .models import ReconstructedMission

KML_NS = "http://www.opengis.net/kml/2.2"
WPML_NS = "http://www.dji.com/wpmz/1.0.2"


def _prettify_xml(elem: ET.Element) -> str:
    rough = ET.tostring(elem, encoding="utf-8")
    parsed = minidom.parseString(rough)
    return parsed.toprettyxml(indent="  ", encoding="utf-8").decode("utf-8")


def _build_mission_config(parent: ET.Element, mission: ReconstructedMission) -> None:
    cfg = ET.SubElement(parent, "wpml:missionConfig")
    ET.SubElement(cfg, "wpml:flyToWaylineMode").text = "safely"
    ET.SubElement(cfg, "wpml:finishAction").text = "goHome"
    ET.SubElement(cfg, "wpml:exitOnRCLost").text = "executeLostAction"
    ET.SubElement(cfg, "wpml:executeRCLostAction").text = "goBack"
    ET.SubElement(cfg, "wpml:takeOffSecurityHeight").text = "2.0"
    ET.SubElement(cfg, "wpml:globalTransitionalSpeed").text = "2.0"

    drone = ET.SubElement(cfg, "wpml:droneInfo")
    ET.SubElement(drone, "wpml:droneEnumValue").text = str(mission.drone_model_code)
    ET.SubElement(drone, "wpml:droneSubEnumValue").text = "0"

    payload = ET.SubElement(cfg, "wpml:payloadInfo")
    ET.SubElement(payload, "wpml:payloadEnumValue").text = str(mission.payload_model_code)
    ET.SubElement(payload, "wpml:payloadSubEnumValue").text = "0"
    ET.SubElement(payload, "wpml:payloadPositionIndex").text = "0"


def build_template_kml(mission: ReconstructedMission) -> str:
    now_ms = str(int(time.time() * 1000))
    kml = ET.Element("kml", {"xmlns": KML_NS, "xmlns:wpml": WPML_NS})
    doc = ET.SubElement(kml, "Document")
    ET.SubElement(doc, "wpml:createTime").text = now_ms
    ET.SubElement(doc, "wpml:updateTime").text = now_ms
    _build_mission_config(doc, mission)

    folder = ET.SubElement(doc, "Folder")
    ET.SubElement(folder, "wpml:templateType").text = "waypoint"
    ET.SubElement(folder, "wpml:templateId").text = "0"
    ET.SubElement(folder, "wpml:autoFlightSpeed").text = str(
        mission.waypoints[0].speed_mps if mission.waypoints else 1.5
    )

    param = ET.SubElement(folder, "wpml:waylineCoordinateSysParam")
    ET.SubElement(param, "wpml:coordinateMode").text = "WGS84"
    ET.SubElement(param, "wpml:heightMode").text = "relativeToStartPoint"

    for wp in mission.waypoints:
        pm = ET.SubElement(folder, "Placemark")
        pt = ET.SubElement(pm, "Point")
        ET.SubElement(pt, "coordinates").text = f"{wp.longitude:.8f},{wp.latitude:.8f}"
        ET.SubElement(pm, "wpml:index").text = str(wp.index)
        ET.SubElement(pm, "wpml:ellipsoidHeight").text = f"{wp.height_m:.2f}"
        ET.SubElement(pm, "wpml:height").text = f"{wp.height_m:.2f}"
        ET.SubElement(pm, "wpml:useGlobalSpeed").text = "0"
        ET.SubElement(pm, "wpml:waypointSpeed").text = f"{wp.speed_mps:.2f}"

    return _prettify_xml(kml)


def build_waylines_wpml(mission: ReconstructedMission) -> str:
    kml = ET.Element("kml", {"xmlns": KML_NS, "xmlns:wpml": WPML_NS})
    doc = ET.SubElement(kml, "Document")
    _build_mission_config(doc, mission)

    folder = ET.SubElement(doc, "Folder")
    ET.SubElement(folder, "wpml:templateId").text = "0"
    ET.SubElement(folder, "wpml:executeHeightMode").text = "relativeToStartPoint"
    ET.SubElement(folder, "wpml:waylineId").text = "0"
    ET.SubElement(folder, "wpml:distance").text = "0"
    ET.SubElement(folder, "wpml:duration").text = "0"
    ET.SubElement(folder, "wpml:autoFlightSpeed").text = str(
        mission.waypoints[0].speed_mps if mission.waypoints else 1.5
    )

    for wp in mission.waypoints:
        pm = ET.SubElement(folder, "Placemark")
        pt = ET.SubElement(pm, "Point")
        ET.SubElement(pt, "coordinates").text = f"{wp.longitude:.8f},{wp.latitude:.8f}"
        ET.SubElement(pm, "wpml:index").text = str(wp.index)
        ET.SubElement(pm, "wpml:executeHeight").text = f"{wp.height_m:.2f}"
        ET.SubElement(pm, "wpml:waypointSpeed").text = f"{wp.speed_mps:.2f}"

        heading = ET.SubElement(pm, "wpml:waypointHeadingParam")
        ET.SubElement(heading, "wpml:waypointHeadingMode").text = "smoothTransition"
        ET.SubElement(heading, "wpml:waypointHeadingAngle").text = f"{wp.heading_deg:.1f}"

        turn = ET.SubElement(pm, "wpml:waypointTurnParam")
        ET.SubElement(turn, "wpml:waypointTurnMode").text = "toPointAndStopWithDiscontinuityCurvature"
        ET.SubElement(turn, "wpml:waypointTurnDampingDist").text = "0.0"

        if wp.trigger_photo:
            ag = ET.SubElement(pm, "wpml:actionGroup")
            ET.SubElement(ag, "wpml:actionGroupId").text = str(wp.index)
            ET.SubElement(ag, "wpml:actionGroupStartIndex").text = str(wp.index)
            ET.SubElement(ag, "wpml:actionGroupEndIndex").text = str(wp.index)
            ET.SubElement(ag, "wpml:actionGroupMode").text = "sequence"

            trigger = ET.SubElement(ag, "wpml:actionTrigger")
            ET.SubElement(trigger, "wpml:actionTriggerType").text = "reachPoint"

            action = ET.SubElement(ag, "wpml:action")
            ET.SubElement(action, "wpml:actionId").text = "0"
            ET.SubElement(action, "wpml:actionActuatorFunc").text = "takePhoto"

    return _prettify_xml(kml)


def export_mission_kmz(mission: ReconstructedMission, output_path: str | Path) -> Path:
    """Write a DJI WPML-compliant .kmz archive containing wpmz/template.kml and wpmz/waylines.wpml."""
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)

    template_xml = build_template_kml(mission)
    waylines_xml = build_waylines_wpml(mission)

    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("wpmz/template.kml", template_xml)
        zf.writestr("wpmz/waylines.wpml", waylines_xml)

    return out