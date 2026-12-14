import xbmc
import xbmcaddon
import xbmcvfs
import json
import shutil
import os
import xml.etree.ElementTree as ET


class UpdateMonitor(xbmc.Monitor):
    def __init__(self):
        super().__init__()

        self.addon = xbmcaddon.Addon()
        addon_path = xbmcvfs.translatePath(self.addon.getAddonInfo('path'))
        addons_dir = os.path.dirname(os.path.dirname(addon_path))

        self.src = os.path.join(addon_path, "resources", "Custom.xml")
        self.homeincludes_path = os.path.join(
            addons_dir, "skin.bald", "1080i", "Includes_Bald_Home.xml")
        self.colors_dir = os.path.join(addons_dir, "skin.bald", "colors")
        self.dest = os.path.join(self.colors_dir, "Custom.xml")

        self.json_command = json.dumps({
            "jsonrpc": "2.0",
            "method": "Settings.SetSettingValue",
            "params": {"setting": "lookandfeel.skincolors", "value": "Custom"},
            "id": 1
        })

    def onNotification(self, sender, method, data):
        if method == 'GUI.OnSkinLoaded':
            current_skin = xbmc.getSkinDir()

            if current_skin == 'skin.bald':
                # If the file is missing, the skin was just installed or updated!
                if os.path.exists(self.src) and os.path.exists(self.colors_dir) and not os.path.exists(self.dest):
                    xbmc.log(
                        "service.skin.bald.monitor: Custom.xml missing, copying now...", xbmc.LOGDEBUG)

                    shutil.copy2(self.src, self.dest)

                    xbmc.executeJSONRPC(self.json_command)
                    xbmc.executebuiltin('ReloadSkin()')

                    # now add the custom XML for episode counts in lists
                    xbmc.log(
                        "service.skin.bald.monitor: updating XML...", xbmc.LOGDEBUG)
                    try:
                        tree = ET.parse(self.homeincludes_path)
                    except FileNotFoundError:
                        xbmc.log(
                            "service.skin.bald.monitor: Includes_Bald_Home.xml not found.", xbmc.LOGDEBUG)
                        return
                    root = tree.getroot()

                    # Find the main group inside Bald_TileMarks -> definition
                    target_group = root.find(
                        ".//include[@name='Bald_TileMarks']/definition/control[@type='group']")

                    if target_group is not None:
                        # Build the new control group
                        new_group = ET.Element("control", {"type": "group"})

                        # Animations
                        anim1 = ET.SubElement(new_group, "animation", {
                                              "effect": "slide", "end": "-$PARAM[check_x],0", "time": "0", "condition": "true"})
                        anim1.text = "Conditional"

                        anim2 = ET.SubElement(new_group, "animation", {
                                              "effect": "slide", "end": "20,0", "time": "0", "condition": "true"})
                        anim2.text = "Conditional"

                        # Position & Visibility
                        ET.SubElement(
                            new_group, "left").text = "$PARAM[check_x]"
                        ET.SubElement(
                            new_group, "top").text = "$PARAM[check_y]"
                        ET.SubElement(
                            new_group, "visible").text = "String.IsEqual(ListItem.DBType,tvshow) | String.IsEqual(ListItem.DBType,season)"

                        # Image Control
                        img = ET.SubElement(
                            new_group, "control", {"type": "image"})
                        ET.SubElement(img, "width").text = "24"
                        ET.SubElement(img, "height").text = "24"
                        tex = ET.SubElement(
                            img, "texture", {"colordiffuse": "bald_field"})
                        tex.text = "bald/dot.png"

                        # Label Control
                        lbl = ET.SubElement(
                            new_group, "control", {"type": "label"})
                        ET.SubElement(lbl, "left").text = "0"
                        ET.SubElement(lbl, "top").text = "0"
                        ET.SubElement(lbl, "width").text = "24"
                        ET.SubElement(lbl, "height").text = "24"
                        ET.SubElement(lbl, "align").text = "center"
                        ET.SubElement(lbl, "aligny").text = "center"
                        ET.SubElement(lbl, "font").text = "Bald_Flag"
                        ET.SubElement(
                            lbl, "label").text = "$INFO[ListItem.Property(TotalEpisodes)]"

                        # Append as the last child of the target group
                        target_group.append(new_group)

                        # Save changes
                        tree.write(self.homeincludes_path, encoding="utf-8",
                                   xml_declaration=True)
                        xbmc.log(
                            "Successfully added the new control group.", xbmc.LOGDEBUG)
                        xbmc.executebuiltin('ReloadSkin()')
                    else:
                        xbmc.log("Could not find the target group.",
                                 xbmc.LOGDEBUG)


if __name__ == '__main__':
    monitor = UpdateMonitor()
    while not monitor.abortRequested():
        if monitor.waitForAbort(1):
            break
