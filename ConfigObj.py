#---------------------------------------------------
#--- ConfigObj
#--- This class implements an object to hold the 
#--- configuration of the LED controller.  It will be
#--- updated whenever the user make a change to an 
#--- attribute of the controlller like the name or
#--- type of a controller.  When a phone app first connects
#--- to the LED controller box, it will call for this
#--- configuration so that it can be updated if a different
#--- phone app made a change to the configuration.  This
#--- object will package the attributes into a json string
#--- and return it to the caller.
#---------------------------------------------------
import ujson as json


class ConfigObj:

    controller1: dict = {"Name": "Ctrl1", "Type": "RGBW", "ChanNames": {"R": "", "G": "", "B": "", "W": ""}}
    controller2: dict = {"Name": "Ctrl2", "Type": "RGBW", "ChanNames": {"R": "", "G": "", "B": "", "W": ""}}
    controller3: dict = {"Name": "Ctrl3", "Type": "RGBW", "ChanNames": {"R": "", "G": "", "B": "", "W": ""}}
    controller4: dict = {"Name": "Ctrl4", "Type": "RGBW", "ChanNames": {"R": "", "G": "", "B": "", "W": ""}}
    
    #--- Only saved scenes will be added to this dictionary. This is to
    #--- prevent having the config data show scenes which are all zero.
    config_dict: dict = {
        "1": controller1,
        "2": controller2,
        "3": controller3,
        "4": controller4,
        "Scenes": {},
        "ControllerName": "None",
        "ConfigVersion": "1.0"
    }


    def __init__(self):
        self.read_config()
#        print("Init Config Obj")


    def __post_init__(self):
        pass
#        if not isinstance(self.age, int) or self.age < 0:
#            raise ValueError("age must be a non-negative integer")

    #----------------------------------------------
    #--- set_rgbw_values_and_brightness
    #--- Copy the RGBW values for a scene into the 
    #--- local config dict and write to file.
    #--- Both sceneNum and aName must be strings.
    #----------------------------------------------
    def set_rgbw_values_and_brightness(self, sceneID, sceneName, isDef, valueDict, brightnessDict):
        if sceneID not in self.config_dict["Scenes"]:
            self.config_dict["Scenes"][sceneID] = {}
        self.config_dict["Scenes"][sceneID]["Name"] = sceneName
        self.config_dict["Scenes"][sceneID]["isDefault"] = isDef
        self.config_dict["Scenes"][sceneID]["RGBWValues"] = valueDict.copy()
        self.config_dict["Scenes"][sceneID]["Brightness"] = brightnessDict.copy()

        self.write_to_file()


    #----------------------------------------------
    #--- set_scene_name
    #--- Both sceneNum and aName must be strings.
    #----------------------------------------------
    def set_scene_name(self, sceneNum, aName):
        self.config_dict["Scenes"][sceneNum]["Name"] = aName
        self.write_to_file()


    #----------------------------------------------
    #--- set_ctrl_name
    #--- Both ctrlNum and aName must be strings.
    #----------------------------------------------
    def set_ctrl_name(self, ctrlNum, aName):
        self.config_dict[ctrlNum]["Name"] = aName
        self.write_to_file()


    #----------------------------------------------
    #--- set_ctrl_type
    #--- Both ctrlNum and aType must be strings.
    #----------------------------------------------
    def set_ctrl_type(self, ctrlNum, aType):
        self.config_dict[ctrlNum]["Type"] = aType
#        print("Setting Ctrl Type: ", aType)
        self.write_to_file()


    #----------------------------------------------
    #--- set_channel_name
    #--- All of ctrlNum, chanNum and aName must be 
    #--- strings. chanNUm must be one of "R", "G",
    #--- "B", or "W".
    #----------------------------------------------
    def set_channel_name(self, ctrlNum, chanNum, aName):
        self.config_dict[ctrlNum]["ChanNames"][chanNum] = aName
        self.write_to_file()


    #----------------------------------------------
    #--- get_ctrl_type
    #--- ctrlNum must be a string. Returns the type
    #--- as a string.
    #--- ctrlNum must be a value from 1 to 4
    #----------------------------------------------
    def get_ctrl_type(self, ctrlNum) -> str:
        return self.config_dict[ctrlNum]["Type"]

    
    #----------------------------------------------
    #--- set_controller_name
    #--- Name must be a string.
    #----------------------------------------------
    def set_controller_name(self, aName):
#        print("controllerName: ", aName, " type: ", type(aName))
        #--- Check for an empty string ---
        if aName.isspace():
            fixedName = 'None'
        else:
            fixedName = aName
            
        self.config_dict["ControllerName"] = fixedName
        self.write_to_file()


    #----------------------------------------------
    #--- read_default_scene
    #--- Scan through saved scenes and look for one
    #--- that is a default. Returns either a scene
    #--- number as a string or "None" if there are
    #--- no scenes or none are set as default.
    #----------------------------------------------
    def read_scene_default(self) -> str:
        retStr = "None"
        
        #--- If a dictionary is empty, it evaluates as false.
        #--- If it has contents, it evaluates as true.
        if self.config_dict["Scenes"]:
            for sceneNum in self.config_dict["Scenes"].keys():
                if self.config_dict["Scenes"][sceneNum]["isDefault"] == "Yes":
                    retStr = sceneNum
                    
        return retStr
    
    
    #----------------------------------------------
    #--- write_to_file
    #--- Both ctrlNum and aType must be strings.
    #----------------------------------------------
    def write_to_file(self):

        config_file_path = "config.json"
        jsonStr = self.to_json()

        try:
            with open(config_file_path, "w") as file:
                json.dump(self.config_dict, file)

        except OSError:
            #--- Failed to open file for write
            print("Failed to open config file for write")
        finally:
            if 'file' in locals():
                file.close()


    #----------------------------------------------------------------
    #--- read_config
    #--- Read the names and config settings from the config file (if
    #--- it exists) and load them into the main config dictionary of
    #--- this object. If the file doesn't exist, load the dictionary 
    #--- with default data.
    #---
    #----------------------------------------------------------------
    def read_config(self):

        config_file_path = "config.json"

        filePath = config_file_path
        try:
            with open(filePath, "r") as file:
                self.config_dict = json.load(file)

        except OSError:
            #--- Failed to open file for read so no
            #--- config data has been saved. Create
            #--- default data to return.
    #        print("Failed to open config file for write")
            self.default_config_data()
        finally:
            if 'file' in locals():
                file.close()

    

    #----------------------------------------------------------------
    #--- default_config_data
    #--- Set default values into the main config structure
    #--- of this object.
    #---
    #----------------------------------------------------------------
    def default_config_data(self):

        self.controller1 = {"Name": "Ctrl1", "Type": "RGBW", "ChanNames": {"R": "", "G": "", "B": "", "W": ""}}
        self.controller2 = {"Name": "Ctrl2", "Type": "RGBW", "ChanNames": {"R": "", "G": "", "B": "", "W": ""}}
        self.controller3 = {"Name": "Ctrl3", "Type": "RGBW", "ChanNames": {"R": "", "G": "", "B": "", "W": ""}}
        self.controller4 = {"Name": "Ctrl4", "Type": "RGBW", "ChanNames": {"R": "", "G": "", "B": "", "W": ""}}
        self.controller1["Name"] = "Ctrl1"        
        self.controller2["Name"] = "Ctrl2"        
        self.controller3["Name"] = "Ctrl3"        
        self.controller4["Name"] = "Ctrl4"        
        self.controller1["Type"] = "RGBW"         
        self.controller2["Type"] = "RGBW"         
        self.controller3["Type"] = "RGBW"         
        self.controller4["Type"] = "RGBW"
        self.controller1["ChanNames"]["R"] = "R"
        self.controller1["ChanNames"]["G"] = "G"
        self.controller1["ChanNames"]["B"] = "B"
        self.controller1["ChanNames"]["W"] = "W"
        self.controller2["ChanNames"]["R"] = "R"
        self.controller2["ChanNames"]["G"] = "G"
        self.controller2["ChanNames"]["B"] = "B"
        self.controller2["ChanNames"]["W"] = "W"
        self.controller3["ChanNames"]["R"] = "R"
        self.controller3["ChanNames"]["G"] = "G"
        self.controller3["ChanNames"]["B"] = "B"
        self.controller3["ChanNames"]["W"] = "W"
        self.controller4["ChanNames"]["R"] = "R"
        self.controller4["ChanNames"]["G"] = "G"
        self.controller4["ChanNames"]["B"] = "B"
        self.controller4["ChanNames"]["W"] = "W"
        self.config_dict["Scenes"] = {}
        self.config_dict["ControllerName"] = "None"
        self.config_dict["ConfigVersion"] = "1.0"


 #       print("Default config data: ", self.config_dict)


    #----------------------------------------------
    #--- to_json
    #--- Dump the configuration dictionary to json
    #--- and return the json string.
    #----------------------------------------------
    def to_json(self) -> str:
        return json.dumps(self.config_dict)


    #---------------------------------------------
    #--- get_dict
    #--- Return the config dictionary so that the
    #--- calling routine can add selected scene and
    #--- relay states if necessary.
    #--------------------------------------------
    def get_dict(self):
        #--- Return a shallow copy of the dictionary in which
        #--- the nested dictionaries are still references to 
        #--- the original ones.
        return self.config_dict.copy()

    