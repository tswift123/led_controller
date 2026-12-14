#-----------------------------------------------------------------
#--- LED Controller
#---
#--- Author: Tom Swift
#--- Creation Date: 4/30/2024
#--- Copyright: Boondocks LLC
#---
#--- This app will take input from a phone app over bluetooth and
#--- set the colors on the specified channel(s) of the controller.
#-----------------------------------------------------------------
from machine import Pin,PWM,unique_id
from utime import sleep, ticks_ms
import ubluetooth as bluetooth
from led_peripheral import LEDPeripheral
import ujson
import neopixel
import math
import ConfigObj
import random

#--- Create a Bluetooth Low Energy (BLE) object
ble = bluetooth.BLE()

#--- Create an instance of the BLESimplePeripheral class with the BLE object
ledPeripheral = LEDPeripheral(ble)

#--- multiplier and divider to set brightness duty cycle
LED_Dimmer_multiply_Array =  (1,  4,  8, 16)
LED_Dimmer_divide_Array =    (16, 16, 16, 16)

Max_RGBW_Array_Index = const(8)
Max_RGB_Array_Index = const(7)
Max_W_Array_Index = const(1)
Max_Dimmer_Index = const(3)

#--- PWM Setup for RGBW ===
PWM_FREQ = 1000  # Hz
rgbw_pins = {
    "1R": PWM(Pin(0)),
    "1G": PWM(Pin(1)),
    "1B": PWM(Pin(2)),
    "1W": PWM(Pin(3)),
    "2R": PWM(Pin(4)),
    "2G": PWM(Pin(5)),
    "2B": PWM(Pin(6)),
    "2W": PWM(Pin(7)),
    "3R": PWM(Pin(8)),
    "3G": PWM(Pin(9)),
    "3B": PWM(Pin(10)),
    "3W": PWM(Pin(11)),
    "4R": PWM(Pin(12)),
    "4G": PWM(Pin(13)),
    "4B": PWM(Pin(14)),
    "4W": PWM(Pin(15))
}

#--- Set frequency for all channels
for pwm in rgbw_pins.values():
    pwm.freq(PWM_FREQ)



rgbw_brightness = {
    "1R": 100,
    "1G": 100,
    "1B": 100,
    "1W": 100,
    "2R": 100,
    "2G": 100,
    "2B": 100,
    "2W": 100,
    "3R": 100,
    "3G": 100,
    "3B": 100,
    "3W": 100,
    "4R": 100,
    "4G": 100,
    "4B": 100,
    "4W": 100
}


saved_rgbw_values = {
    "1R": 0,
    "1G": 0,
    "1B": 0,
    "1W": 0,
    "2R": 0,
    "2G": 0,
    "2B": 0,
    "2W": 0,
    "3R": 0,
    "3G": 0,
    "3B": 0,
    "3W": 0,
    "4R": 0,
    "4G": 0,
    "4B": 0,
    "4W": 0
}

#--- Define an object to hold the configuration settings.
global cfgObj
cfgObj = ConfigObj.ConfigObj()

global selectedScene;
selectedScene = "None"

#------------------------------------------------
#--- set_selected_scene
#--- This function sets the currently selected scene.
#--- It updates the global selectedScene variable.
#------------------------------------------------
def set_selected_scene(sceneNum):
    global selectedScene
    selectedScene = sceneNum


#------------------------------------------------
#--- set_channel_names 
#--- This function is used to set the names of the
#--- channels of the passed in controller number.
#--- jsonData contains only the channel names dictionary.
#--- jsonData is the dictionary of channel names from the 
#--- json string.
#------------------------------------------------
def set_channel_names(ctrlNum, jsonData):
    
    #--- Since the controller number will have already
    #--- been set, we can use that to control how the
    #--- names will be set. For RGBW and RGB+1 types,
    #--- put the name in the "R" channel.
    localCtrlType = cfgObj.get_ctrl_type(ctrlNum)
    if "RGBW" == localCtrlType:
        if "RGBW" in jsonData:
            cfgObj.set_channel_name(ctrlNum, 'R', jsonData["RGBW"])
        else:
            print("Invalid ctrl type and chan names. Type: ", localCtrlType, " Names: ", jsonData)

    if "RGB+1" == localCtrlType:
        if ("RGB" in jsonData) or ("W" in jsonData):
            if "RGB" in jsonData:
                cfgObj.set_channel_name(ctrlNum, 'R', jsonData["RGB"])
            if 'W' in jsonData:
                cfgObj.set_channel_name(ctrlNum, 'W', jsonData["W"])
        else:
            print("Invalid ctrl type and chan names. Type: ", localCtrlType, " Names: ", jsonData)

    if "4Chan" == localCtrlType:
        if ("R" in jsonData) or ("G" in jsonData) or ("B" in jsonData) or ("W" in jsonData):
            if "R" in jsonData:
                cfgObj.set_channel_name(ctrlNum, 'R', jsonData["R"])
            if "G" in jsonData:
                cfgObj.set_channel_name(ctrlNum, 'G', jsonData["G"])
            if "B" in jsonData:
                cfgObj.set_channel_name(ctrlNum, 'B', jsonData["B"])
            if 'W' in jsonData:
                cfgObj.set_channel_name(ctrlNum, 'W', jsonData["W"])
        else:
            print("Invalid ctrl type and chan names. Type: ", localCtrlType, " Names: ", jsonData)

    refresh_config_bytes()


#------------------------------------------------
#--- set_rgbw
#--- This function sets the RGBW values for a single
#--- Controller.  It takes in the contoller number, 
#--- and the 4 RGBW values in the range of 0 to 255
#--- and the brightness value of 0 to 3.  
#--- It then converts them to the duty cycle for the 
#--- LED channels and set the values into the LED.
#--- This is used by the JSON parsing routine but is
#--- primarily used by the set brightness to change
#--- an LEDs brightness given saved values.
#--- rb, gb, bb, and wb are the brightness indexes.
#------------------------------------------------
def set_rgbw(ctrlNum, r, g, b, w, rb, gb, bb, wb):


    #--- Brightness ratios
    mulr = rb
    divr = 100
    mulg = gb
    divg = 100
    mulb = bb
    divb = 100
    mulw = wb
    divw = 100
        
    if 1 == ctrlNum:
        # Convert 0–255 to 0–65535 duty cycle
        rgbw_pins["1R"].duty_u16(int(r / 255 * 65535 * mulr / divr))
        rgbw_pins["1G"].duty_u16(int(g / 255 * 65535 * mulg / divg))
        rgbw_pins["1B"].duty_u16(int(b / 255 * 65535 * mulb / divb))
        rgbw_pins["1W"].duty_u16(int(w / 255 * 65535 * mulw / divw))


    if 2 == ctrlNum:
        # Convert 0–255 to 0–65535 duty cycle
        rgbw_pins["2R"].duty_u16(int(r / 255 * 65535 * mulr / divr))
        rgbw_pins["2G"].duty_u16(int(g / 255 * 65535 * mulg / divg))
        rgbw_pins["2B"].duty_u16(int(b / 255 * 65535 * mulb / divb))
        rgbw_pins["2W"].duty_u16(int(w / 255 * 65535 * mulw / divw))

    if 3 == ctrlNum:
        # Convert 0–255 to 0–65535 duty cycle
        rgbw_pins["3R"].duty_u16(int(r / 255 * 65535 * mulr / divr))
        rgbw_pins["3G"].duty_u16(int(g / 255 * 65535 * mulg / divg))
        rgbw_pins["3B"].duty_u16(int(b / 255 * 65535 * mulb / divb))
        rgbw_pins["3W"].duty_u16(int(w / 255 * 65535 * mulw / divw))

    if 4 == ctrlNum:
        # Convert 0–255 to 0–65535 duty cycle
        rgbw_pins["4R"].duty_u16(int(r / 255 * 65535 * mulr / divr))
        rgbw_pins["4G"].duty_u16(int(g / 255 * 65535 * mulg / divg))
        rgbw_pins["4B"].duty_u16(int(b / 255 * 65535 * mulb / divb))
        rgbw_pins["4W"].duty_u16(int(w / 255 * 65535 * mulw / divw))



#------------------------------------------------
#--- set_one_value
#--- The interrupt routine will have parsed out the
#--- controller number, the channel key, and the 
#--- value.  Save the value and then set the LED
#--- value and brightness.
#------------------------------------------------
def set_one_value(ctrlNum, chanKey, chanValue):

#    print("Controller: " + ctrlNum + " Chan key: " + chanKey + " Chan value: " + str(chanValue))

    saved_rgbw_values[ctrlNum + chanKey] = int(chanValue)
    brightValue = rgbw_brightness[ctrlNum + chanKey]
    finalBright = brightValue / 100
    scaledValue = int(chanValue) / 255 * 65535
    finalValue = int(scaledValue * finalBright)
#    print("Bright: ", finalBright, " RGBW Value: ", chanValue, " Scaled Value: ", scaledValue, " Final Value: ", finalValue)

    # Convert 0–255 to 0–65535 duty cycle and set the actual LED.
    # Brightness ratio is a scale of 1 to 100
#    rgbw_pins[ctrlNum + chanKey].duty_u16(int(saved_rgbw_values[ctrlNum + chanKey] / 255 * 65535 * brightValue / 100))
    rgbw_pins[ctrlNum + chanKey].duty_u16(int(scaledValue * finalBright))


#------------------------------------------------
#--- set_one_brightness
#--- The interrupt routine will have parsed out the
#--- controller number, the channel key, and the 
#--- brightness value.  Save the value and then set
#--- the LED value and brightness.
#------------------------------------------------
def set_one_brightness(ctrlNum, chanKey, brightValue):

#    print("Controller: " + ctrlNum + " Chan key: " + chanKey + " bright value: " + str(brightValue))
    rgbw_brightness[ctrlNum + chanKey] = int(brightValue)
    rgbw_value = saved_rgbw_values[ctrlNum + chanKey]
    finalBright = int(brightValue) / 100
    scaledValue = int(rgbw_value) / 255 * 65535
    finalValue = int(scaledValue * finalBright)
#    print("Bright: ", finalBright, " RGBW Value: ", rgbw_value, " Scaled Value: ", scaledValue, " Final Value: ", finalValue)

    # Convert 0–255 to 0–65535 duty cycle and set the actual LED.
    # Brightness ratio is a scale of 1 to 100
#    rgbw_pins[ctrlNum + chanKey].duty_u16(int(rgbw_value / 255 * 65535 * int(brightValue) / 100))
    rgbw_pins[ctrlNum + chanKey].duty_u16(int(scaledValue * finalBright))



#----------------------------------------------------------------
#--- save_scene_config
#--- Take the passed in id, name and file path and writes
#--- the name and all LED values and LED brightness out to a file.
#---
#----------------------------------------------------------------
def save_scene_config(sceneID, sceneName, isDef, filePath):

    localDict = {}
    ledValues = {}
    ledDims = {}

    ledValues["1R"] = saved_rgbw_values["1R"]
    ledValues["1G"] = saved_rgbw_values["1G"]
    ledValues["1B"] = saved_rgbw_values["1B"]
    ledValues["1W"] = saved_rgbw_values["1W"]
    ledValues["2R"] = saved_rgbw_values["2R"]
    ledValues["2G"] = saved_rgbw_values["2G"]
    ledValues["2B"] = saved_rgbw_values["2B"]
    ledValues["2W"] = saved_rgbw_values["2W"]
    ledValues["3R"] = saved_rgbw_values["3R"]
    ledValues["3G"] = saved_rgbw_values["3G"]
    ledValues["3B"] = saved_rgbw_values["3B"]
    ledValues["3W"] = saved_rgbw_values["3W"]
    ledValues["4R"] = saved_rgbw_values["4R"]
    ledValues["4G"] = saved_rgbw_values["4G"]
    ledValues["4B"] = saved_rgbw_values["4B"]
    ledValues["4W"] = saved_rgbw_values["4W"]

    ledDims["1R"] = rgbw_brightness["1R"]
    ledDims["1G"] = rgbw_brightness["1G"]
    ledDims["1B"] = rgbw_brightness["1B"]
    ledDims["1W"] = rgbw_brightness["1W"]
    ledDims["2R"] = rgbw_brightness["2R"]
    ledDims["2G"] = rgbw_brightness["2G"]
    ledDims["2B"] = rgbw_brightness["2B"]
    ledDims["2W"] = rgbw_brightness["2W"]
    ledDims["3R"] = rgbw_brightness["3R"]
    ledDims["3G"] = rgbw_brightness["3G"]
    ledDims["3B"] = rgbw_brightness["3B"]
    ledDims["3W"] = rgbw_brightness["3W"]
    ledDims["4R"] = rgbw_brightness["4R"]
    ledDims["4G"] = rgbw_brightness["4G"]
    ledDims["4B"] = rgbw_brightness["4B"]
    ledDims["4W"] = rgbw_brightness["4W"]

    #--- Save the values and brightness to the config object so that they can be
    #--- included in the config message to the central.
    cfgObj.set_rgbw_values_and_brightness(sceneID, sceneName, isDef, ledValues, ledDims)

    cfgData = {}
    cfgData["Name"] = sceneName
    cfgData["isDefault"] = isDef
    cfgData["RGBWValues"] = ledValues
    cfgData["Brightness"] = ledDims

    localDict[sceneID] = cfgData

    try:
        with open(filePath, "w") as file:
            ujson.dump(localDict, file)

    except OSError:
        #--- Failed to open file for write
        print("Failed to open config file for write")
    finally:
        if 'file' in locals():
            file.close()


#----------------------------------------------------------------
#--- refresh_config_bytes
#--- Recompute the config JSON from cfgObj and push the updated
#--- bytes into ledPeripheral so reconnecting centrals get
#--- the current config rather than the startup snapshot.
#----------------------------------------------------------------
def refresh_config_bytes():

    localDict = cfgObj.get_dict()    # shallow copy
    
    #--- If the controller has a scene set, add it
    #--- to the config message so a second phone
    #--- can get the correct state.
    localDict["SelectedScene"] = selectedScene

    #--- Only include LED states if at least one LED has a non-zero value.
    if (saved_rgbw_values["1R"] + saved_rgbw_values["1G"] + saved_rgbw_values["1B"] + saved_rgbw_values["1W"] +
        saved_rgbw_values["2R"] + saved_rgbw_values["2G"] + saved_rgbw_values["2B"] + saved_rgbw_values["2W"] +
        saved_rgbw_values["3R"] + saved_rgbw_values["3G"] + saved_rgbw_values["3B"] + saved_rgbw_values["3W"] +
        saved_rgbw_values["4R"] + saved_rgbw_values["4G"] + saved_rgbw_values["4B"] + saved_rgbw_values["4W"] > 0):
        localDict["LEDValueStates"] = saved_rgbw_values
        localDict["LEDBrightStates"] = rgbw_brightness
        

    cfgStr = ujson.dumps(localDict)
    cfgBytes = cfgStr.encode('utf-8')
    cfgBytes += b'\n'
    ledPeripheral.set_long_string_data(cfgBytes)


#----------------------------------------------------------------
#--- save_scene
#--- Take the passed in json string, parses out the scene name
#--- and scene ID and writes the name and all LED values and
#--- LED brightness out to a file.
#---
#----------------------------------------------------------------
def save_scene(data):
 #   print("In save scene. Got data: ", data)

    if list(data.keys())[0] in ["1", "2", "3", "4", "5", "6", "7", "8"]:
        sceneKey = list(data.keys())[0]

        if "isDefault" in data[sceneKey]:
            isDef = data[sceneKey]["isDefault"]
        else:
            isDef = "No"

        file_path = "Scene{}.json".format(sceneKey)
        aName = data[sceneKey]["Name"]
        set_selected_scene(sceneKey)
        save_scene_config(sceneKey, aName, isDef, file_path)
    else:
        print("Invalid scene key: ", list(data.keys())[0])

    refresh_config_bytes()


#----------------------------------------------------------------
#--- set_a_scene
#--- Once the scene data has been read from a file, this function
#--- takes the data and sets all of the brightness and LED values.
#---
#----------------------------------------------------------------
def set_a_scene(data):
    dims = {}
    dims = data["Brightness"]
    rgbw_brightness["1R"] = dims["1R"]
    rgbw_brightness["1G"] = dims["1G"]
    rgbw_brightness["1B"] = dims["1B"]
    rgbw_brightness["1W"] = dims["1W"]
    rgbw_brightness["2R"] = dims["2R"]
    rgbw_brightness["2G"] = dims["2G"]
    rgbw_brightness["2B"] = dims["2B"]
    rgbw_brightness["2W"] = dims["2W"]
    rgbw_brightness["3R"] = dims["3R"]
    rgbw_brightness["3G"] = dims["3G"]
    rgbw_brightness["3B"] = dims["3B"]
    rgbw_brightness["3W"] = dims["3W"]
    rgbw_brightness["4R"] = dims["4R"]
    rgbw_brightness["4G"] = dims["4G"]
    rgbw_brightness["4B"] = dims["4B"]
    rgbw_brightness["4W"] = dims["4W"]

    ledValues = data["RGBWValues"]
    #--- Save for later brightness adjustment
    saved_rgbw_values["1R"] = ledValues["1R"]
    saved_rgbw_values["1G"] = ledValues["1G"]
    saved_rgbw_values["1B"] = ledValues["1B"]
    saved_rgbw_values["1W"] = ledValues["1W"]
    saved_rgbw_values["2R"] = ledValues["2R"]
    saved_rgbw_values["2G"] = ledValues["2G"]
    saved_rgbw_values["2B"] = ledValues["2B"]
    saved_rgbw_values["2W"] = ledValues["2W"]
    saved_rgbw_values["3R"] = ledValues["3R"]
    saved_rgbw_values["3G"] = ledValues["3G"]
    saved_rgbw_values["3B"] = ledValues["3B"]
    saved_rgbw_values["3W"] = ledValues["3W"]
    saved_rgbw_values["4R"] = ledValues["4R"]
    saved_rgbw_values["4G"] = ledValues["4G"]
    saved_rgbw_values["4B"] = ledValues["4B"]
    saved_rgbw_values["4W"] = ledValues["4W"]

    #--- Set the actual LEDs
    set_rgbw(   1,
                saved_rgbw_values["1R"],
                saved_rgbw_values["1G"],
                saved_rgbw_values["1B"],
                saved_rgbw_values["1W"],
                rgbw_brightness["1R"],
                rgbw_brightness["1G"],
                rgbw_brightness["1B"],
                rgbw_brightness["1W"]
            )
    
    set_rgbw(   2,
                saved_rgbw_values["2R"],
                saved_rgbw_values["2G"],
                saved_rgbw_values["2B"],
                saved_rgbw_values["2W"],
                rgbw_brightness["2R"],
                rgbw_brightness["2G"],
                rgbw_brightness["2B"],
                rgbw_brightness["2W"]
            )

    set_rgbw(   3,
                saved_rgbw_values["3R"],
                saved_rgbw_values["3G"],
                saved_rgbw_values["3B"],
                saved_rgbw_values["3W"],
                rgbw_brightness["3R"],
                rgbw_brightness["3G"],
                rgbw_brightness["3B"],
                rgbw_brightness["3W"]
            )

    set_rgbw(   4,
                saved_rgbw_values["4R"],
                saved_rgbw_values["4G"],
                saved_rgbw_values["4B"],
                saved_rgbw_values["4W"],
                rgbw_brightness["4R"],
                rgbw_brightness["4G"],
                rgbw_brightness["4B"],
                rgbw_brightness["4W"]
            )



#----------------------------------------------------------------
#--- load_scene
#--- The "SelectScene" command has already been parse out by the
#--- interrupt handler so only the scene number is passed in.
#--- Retrieve that scene from a file and turn on the LEDs.
#---
#----------------------------------------------------------------
def load_scene(sceneNum):
    
    file_path = ""
    sceneKey = ""

    if sceneNum in ["1", "2", "3", "4", "5", "6", "7", "8"]:
        file_path = "Scene{}.json".format(sceneNum)
        sceneKey = sceneNum

    else:
        print("Invalid scene number: ", sceneNum)
        return 

    sceneData = {}

    try:
        with open(file_path, "r") as file:
            sceneData = ujson.load(file)
            set_a_scene(sceneData[sceneKey])
            set_selected_scene(sceneNum)

    except OSError:
        #--- Failed to open file for read so no
        #--- scene data has been saved. Nothing
        #--- to do.
#        print("Failed to open config file for write")
        pass
    finally:
        if 'file' in locals():
            file.close()


#----------------------------------------------------------------
#--- all_off
#--- Turn all LEDs off and set brightness to max.
#---
#----------------------------------------------------------------
def all_off():
    saved_rgbw_values["1R"] = 0
    saved_rgbw_values["1G"] = 0
    saved_rgbw_values["1B"] = 0
    saved_rgbw_values["1W"] = 0
    saved_rgbw_values["2R"] = 0
    saved_rgbw_values["2G"] = 0
    saved_rgbw_values["2B"] = 0
    saved_rgbw_values["2W"] = 0
    saved_rgbw_values["3R"] = 0
    saved_rgbw_values["3G"] = 0
    saved_rgbw_values["3B"] = 0
    saved_rgbw_values["3W"] = 0
    saved_rgbw_values["4R"] = 0
    saved_rgbw_values["4G"] = 0
    saved_rgbw_values["4B"] = 0
    saved_rgbw_values["4W"] = 0
    rgbw_brightness["1R"] = 100
    rgbw_brightness["1G"] = 100
    rgbw_brightness["1B"] = 100
    rgbw_brightness["1W"] = 100
    rgbw_brightness["2R"] = 100
    rgbw_brightness["2G"] = 100
    rgbw_brightness["2B"] = 100
    rgbw_brightness["2W"] = 100
    rgbw_brightness["3R"] = 100
    rgbw_brightness["3G"] = 100
    rgbw_brightness["3B"] = 100
    rgbw_brightness["3W"] = 100
    rgbw_brightness["4R"] = 100
    rgbw_brightness["4G"] = 100
    rgbw_brightness["4B"] = 100
    rgbw_brightness["4W"] = 100
    set_rgbw(1, 0, 0, 0, 0, 100, 100, 100, 100)
    set_rgbw(2, 0, 0, 0, 0, 100, 100, 100, 100)
    set_rgbw(3, 0, 0, 0, 0, 100, 100, 100, 100)
    set_rgbw(4, 0, 0, 0, 0, 100, 100, 100, 100)
    set_selected_scene("None")

    refresh_config_bytes()


#----------------------------------------------------------------
#--- setBrightness
#--- The first key in the json string is the controller number.
#--- Look for the RGBW values and set the brightness.
#---
#--- duty_u16 is ratio of duty_cycle / 65535
#--- So we have to convert 0 to 255 into 0 to 65535
#----------------------------------------------------------------
def setBrightness(data):
#    print("setBright Data received: ", data)  # Print the received data

    ctrlNum = next(iter(data)) 
#    print("First key: ", ctrlNum)

    #--- If an individual LED it being changed, that invalidates any
    #--- scene that was set. So reset.
    set_selected_scene("None")
    
    if 'R' in data[ctrlNum]:
        set_one_brightness(ctrlNum, 'R', data[ctrlNum]['R'])
    if 'G' in data[ctrlNum]:
        set_one_brightness(ctrlNum, 'G', data[ctrlNum]['G'])
    if 'B' in data[ctrlNum]:
        set_one_brightness(ctrlNum, 'B', data[ctrlNum]['B'])
    if 'W' in data[ctrlNum]:
        set_one_brightness(ctrlNum, 'W', data[ctrlNum]['W'])



#----------------------------------------------------------------
#--- setLED
#--- The first key in the json string is the controller number.
#--- Look for and set the RGBW values.
#--- 
#---
#--- duty_u16 is ratio of duty_cycle / 65535
#--- So we have to convert 0 to 255 into 0 to 65535
#----------------------------------------------------------------
def setLED(data):
#    print("setLED Data received: ", data)  # Print the received data

    #--- There should only be a message for a single controller
    localDict = {}
    ctrlNum = next(iter(data))
#    print("Controller: ", ctrlNum)

    #--- If an individual LED it being set, that invalidates any
    #--- scene that was set. So reset.
    set_selected_scene("None")
    
    if 'R' in data[ctrlNum]:
        set_one_value(ctrlNum, 'R', data[ctrlNum]['R'])
    if 'G' in data[ctrlNum]:
        set_one_value(ctrlNum, 'G', data[ctrlNum]['G'])
    if 'B' in data[ctrlNum]:
        set_one_value(ctrlNum, 'B', data[ctrlNum]['B'])
    if 'W' in data[ctrlNum]:
        set_one_value(ctrlNum, 'W', data[ctrlNum]['W'])

    return


#--------------------------------------------------------------------
#--- on_ledOps_rx
#--- Define a callback function to handle received data to manipulate
#--- one or more LEDs.
#--- The first key in the json string is the commmand. Parse and pass
#--- of the data to the appropriate routine.
#--------------------------------------------------------------------
def on_ledOps_rx(data):
    print("ledOps Data received: ", data)  # Print the received data

    #--- There should only be a message for a single controller
    localDict = {}
    dataStr = data.decode('utf-8')
    localDict = ujson.loads(dataStr)
    ledCommand = next(iter(localDict))
#    print("Command: ", ledCommand)

    if ledCommand == "SetLED":
        setLED(localDict[ledCommand])

    elif ledCommand == "SetBrightness":
        setBrightness(localDict[ledCommand])

    elif ledCommand == "AllOff":
        all_off()
    else:
        print("Unknown ledOps command: ", ledCommand)


    return


#----------------------------------------------------------------
#--- on_sceneOps_rx
#--- Define a callback function to handle a received command
#--- to select a predefined scene.
#---
#----------------------------------------------------------------
def on_sceneOps_rx(data):
    print("sceneOps Data received: ", data)  # Print the received data

    #--- The only data is the scene number.
    localDict = {}
    dataStr = data.decode('utf-8')
    localDict = ujson.loads(dataStr)
 
    if "SelectScene" in localDict:
        load_scene(localDict["SelectScene"])

    elif "SaveScene" in localDict:
        save_scene(localDict["SaveScene"])

    else:
        print("Invalid sceneOps key: ", list(localDict.keys())[0])


#----------------------------------------------------------------
#--- on_setCtrlType_rx
#--- Define a callback function to handle the json message to set
#--- the controller type, name, and channel names.
#--- The first key in the json string is the controller number.
#--- Get the controller type and call the appropriate
#--- LED setting function.
#--- 
#----------------------------------------------------------------
def on_setCtrlType_rx(data):
    print("setCtrlType Data received: ", data)  # Print the received data

    #--- There should only be a message for a single controller
    localDict = {}
    dataStr = data.decode('utf-8')
    localDict = ujson.loads(dataStr)
    ctrlNum = next(iter(localDict))
    cfgObj.set_ctrl_type(ctrlNum, localDict[ctrlNum]['Type'])
    cfgObj.set_ctrl_name(ctrlNum, localDict[ctrlNum]['Name'])
    chanNames = localDict[ctrlNum]['ChanNames']
    set_channel_names(ctrlNum, chanNames)
    refresh_config_bytes()


#----------------------------------------------------------------
#--- on_setID_rx
#--- Define a callback function to handle a received command
#--- to set the ID of the controller box.
#---
#--- REMOVE BEFORE FLIGHT - Currently the ID is only read by
#--- the central so this function is not used. In the future
#--- we might want to be able to set the ID from the app.
#----------------------------------------------------------------
def on_setID_rx(data):
    print("setID Data received: ", data)  # Print the received data

    #--- It doesn't matter what the message is, we are just
    #--- turning everything off.
    localDict = {}
    dataStr = data.decode('utf-8')
    localDict = ujson.loads(dataStr)
    #--- REMOVE BEFORE FLIGHT - Do something with the data.


#----------------------------------------------
#--- on_controllerName_rx
#--- This is the callback function that will be called
#--- when a controllerName command is received from the 
#--- phone app (central controller). It will extract 
#--- the name from the received data and save
#--- the name and write the config file.
#----------------------------------------------
def on_controllerName_rx(data):
    print(f"Received controller name command: {data}")
    controllerDict = {}
    dataStr = data.decode('utf-8')  # Decode bytes to string
    controllerDict = ujson.loads(dataStr)  # Parse JSON string to dictionary
#    print("Controller name dict: ", controllerDict)

    #--- Should only be one but loop through the dict just in case. 
    #--- ControllerName is the key and the name is the value.
    for key, controllerName in controllerDict.items():
#        print(f"{key}: {controllerName}")
        cfgObj.set_controller_name(controllerDict['ControllerName'])

    #--- Refresh the long string so that a second connecting app will get
    #--- the updated config with the new  names, scene names and  values.
    refresh_config_bytes()
    

#----------------------------------------------------------------
#--- load_default_scene
#--- When the controller starts up, get the default scene number 
#--- from the config data. If the default is 'None', no action is
#--- needed.
#---
#----------------------------------------------------------------
def load_default_scene():

    #--- Try to read the ID from the config.
    idStr = cfgObj.read_scene_default()
    
    if idStr == 'None':
        pass
    elif idStr in ['1', '2', '3', '4', '5', '6', '7', '8']:
        load_scene(idStr)
    else:
        print("Invalid default scene number saved in file: ", idStr)


#----------------------------------------------------------------
#--- genrate_id
#--- When the controller starts up, look for a file with the ID.
#--- If the file is not found, generate a random 4-digit ID,
#--- set it in the read ID characteristic, and write it to a 
#--- file for next time.
#---
#----------------------------------------------------------------
def generate_id():

    #--- Try to read the ID from a file. If the file doesn't exist, 
    #--- generate a random ID and write it to the file.
    idStr = ""
    try:
        with open("ID.txt", "r") as file:
            idStr = file.read().strip()
            print("Read ID from file: ", idStr)
            ledPeripheral.set_local_ID(idStr)

    except OSError:
#        #--- Failed to open file for read so generate a random ID and write it to the file.
#        random_id_int = random.randint(1, 9999)
#        idStr = "{:04d}".format(random_id_int)
#        print("Generated random ID: ", idStr)
#        ledPeripheral.set_local_ID(idStr)

        #--- Failed to open file for read so get the MAC.
        raw_id_bytes = ledPeripheral.return_mac_bytes()
        unique_id_hex = ""
        for b in raw_id_bytes:
            unique_id_hex += "{:02X}".format(b) + ":"
        #--- Now have something like 28:CD:C1:0A:37:2C:
        #--- Get the least significant bytes and not
        #--- the trailing colon which should be unique.
        idStr = unique_id_hex[9:17]
        print("Discovered MAC ID: ", idStr)
        ledPeripheral.set_local_ID(idStr)

        try:
            with open("ID.txt", "w") as file:
                file.write(idStr)
                print("Wrote ID to file: ", idStr)

        except OSError:
            #--- Failed to open file for write
            print("Failed to open ID file for write")
        finally:
            if 'file' in locals():
                file.close()




#----------------------------------------------------------
#--- main
#----------------------------------------------------------
def main():

    try:
        print("Setting up")

    #--- FROM THE SDK: RP2040 does not have an on-board unique identifier 
    #--- (all instances of RP2040 silicon are identical and have no persistent state). 
    #--- However, RP2040 boots from serial NOR flash devices which have at least a 
    #--- 64-bit unique ID as a standard feature, and there is a 1:1 association between 
    #--- RP2040 and flash, so this is suitable for use as a unique identifier for an RP2040-based board.
    #---
    #--- unique_id() returns an 8 byte number.  Instead, we will generate a random 
    #--- 4 digit number to identify Boondocks module.

#        unique_id_bytes = unique_id()
#        unique_id_hex = ""
#        for b in unique_id_bytes:
#            unique_id_hex += "{:02X}".format(b) + ":"
#    #--- This pico's UUID
#        print("Pico Unique ID: ", unique_id_hex)

        #--- Generate a random integer of 1..9999 as zero-padded 4-char string
        generate_id()

        #--- Get the unique_id_hex (MAC) from a file if saved, or
        #--- read it from the pico and write it to the file.
        generate_id()

        #--- Check for a default scene and load if necessary.
        load_default_scene()
        
        #--- load_default_scene may, or may not have updated the led
        #--- states and selected scene.
        #--- Get the config config data from the ConfigObj which reads it
        #--- file if it exists, or generates default data. Then write the config
        #--- string to the read characteristic so the app can get it
        #--- after appending a '\n' to the indicate the end of the string.
        refresh_config_bytes()

        while True:
            if ledPeripheral.is_connected():    # Check if a BLE connection is established
                #--- Make sure callbacks are set.
                if ledPeripheral._ledOps_callback is None:
                    print("Connection Ready")
                    ledPeripheral.set_ledOps_callback(on_ledOps_rx)   # Set the callback function for data reception
                    ledPeripheral.set_sceneOps_callback(on_sceneOps_rx)
                    ledPeripheral.set_setCtrlType_callback(on_setCtrlType_rx)
                    ledPeripheral.set_controllerName_callback(on_controllerName_rx)
                                  
                sleep(1)

    except KeyboardInterrupt:
        print("Finished.")
        print("Inner except")
        all_off()


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print("Outer except")

