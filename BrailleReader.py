from alive_progress import alive_bar
from copy import deepcopy
import csv
import cv2
from datetime import datetime
import glob
import json
import math
import numpy as np
import os
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageEnhance
import re
import shutil
import signal
import sys
import tempfile
import textwrap
import traceback


#The function "get_terminal_dimensions()" will return the number of columns 
#and rows in the console, to allow to properly format the text and dividers.
def get_terminal_dimensions():
    #Detect columns (width) and lines (height)
    #Returns a named tuple; default fallback is (80, 24)
    size = shutil.get_terminal_size(fallback=(80, 24))
    return int(size.columns * 0.75), int(size.lines)

#The function "hex_2_rgba_tuple()" extracts a 
#color Hex code from a string argument and returns 
#the corresponding RGBA tuple, where an A channel 
#value of 255 (fully opaque) being included if there 
#was no transparency information in the hex code string.
def hex_2_rgb_tuple(hex_input_string):
    #A search result with a pattern of three or more consecutive characters 
    #that are either a digit 0-9 or a letter among A-F (upper or lowercase) 
    #is captured in the "hex_search_result" variable. If the result wasn't 
    #"None", then the "if" statement below would run. 
    hex_search_result = re.search(r"[a-fA-F0-9]{3,}", hex_input_string)
    if hex_search_result:
        #The string from the group zero of "hex_search_result" is stored in "hex_string"
        hex_string = hex_search_result.group(0)
        #If a 3- or 4-digit shorthand hex form is used, then all of the digits will be duplicated.
        #If the 3- or 6-character hex form has been provided, then the full transparency A channel 
        #"FF" will be suffixed to the end of the hex code.
        if len(hex_string) == 3:
            hex_string = 2 * hex_string[0] + 2 * hex_string[1] + 2 * hex_string[2] + "FF"
        elif len(hex_string) == 4:
            hex_string = 2 * hex_string[0] + 2 * hex_string[1] + 2 * hex_string[2] + 2 * hex_string[3]
        elif len(hex_string) == 6:
            hex_string += "FF"
        #The "hex_string" is sliced in three sections of two characters starting
        #at the index zero and each two-character slice is casted to an integer
        #in base 16, giving the RGB values that are stored in the list "rgb_list".
        rgba_tuple = (int(hex_string[0:2], 16), int(hex_string[2:4], 16), int(hex_string[4:6], 16), int(hex_string[6:8], 16))
        return rgba_tuple

#The function "get_rgb_tuple_from_string()" will extract the R, G and B 
#channel values from a comma-separated string of digits and return the 
#tuple of RGB values if all of these values were comprised within the 
#bounds of 0-255, inclusively, or "False" otherwise. If there were 
#no regex matches for such a sequence to begin with, "None" will be returned.
def get_rgb_tuple_from_string(rgb_string):
    #In case the value of "rgb_string" was already 
    #a tuple, it will be converted to a string.
    rgb_string = str(rgb_string)
    rgb_string_candidates_hits = re.findall(r"[\d]+,[ ]*[\d]+,[ ]*[\d]+", rgb_string)
    
    if rgb_string_candidates_hits:
        rgb_tuple_candidates = [int(number_string.strip()) for number_string in rgb_string_candidates_hits[0].split(",")]
        #Making sure each RGB channel's values are within the bounds of 0 to 255, inclusively.
        filtered_out_rgb_tuple_candidates = [integer for integer in rgb_tuple_candidates if integer >= 0 and integer <= 255]
        if len(filtered_out_rgb_tuple_candidates) >= 3:
            return (filtered_out_rgb_tuple_candidates[0], filtered_out_rgb_tuple_candidates[1], filtered_out_rgb_tuple_candidates[2])
        else:
            return False        
    else:
        return None

#The function "is_valid_positive_non_zero_int_or_float" will validate the data 
#stored in the dictionary obtained from the "json_settings.json" file to make 
#sure it is not "NaN" or "Infinity" (not "math.isfinite(number)") and make sure 
#that the number either an integer or a float and also exclude negative and zero 
#numbers "number <= 0". It will return "True" if the number is a valid
#("else" statement) integer and "False" otherwise ("if" statement).
def is_valid_positive_non_zero_int_or_float(number):
    if not math.isfinite(number) or not isinstance(number, (int, float)) or number <= 0: 
        return False
    else:
        return True

#The function "is_valid_positive_int_or_float" will validate the data stored 
#in the dictionary obtained from the "json_settings.json" file to make sure 
#it is not "NaN" or "Infinity" (not "math.isfinite(number)") and make sure 
#that the number is either a positive integer or a float. It will return 
#"True" if the number is a valid ("else" statement) integer and "False" 
#otherwise ("if" statement).   
def is_valid_positive_int_or_float(number):
    if not math.isfinite(number) or not isinstance(number, (int, float)) or number < 0:
        return False
    else:
        return True

#The function "is_valid_int_or_float" will validate the data stored 
#in the dictionary obtained from the "json_settings.json" file to make sure 
#it is not "NaN" or "Infinity" (not "math.isfinite(number)") and make sure 
#that the number is either an integer or a float. It will return "True" if 
#the number is a valid ("else" statement) integer and "False" otherwise 
#("if" statement).   
def is_valid_int_or_float(number):
    if not math.isfinite(number) or not isinstance(number, (int, float)):
        return False
    else:
        return True

#The function "atomic_save()" will create a temporary JSON file with the updated changes.
#If the files is created successfully, then the files will be swapped. If a problem is 
#encountered, the temp file will be unlinked and an error log will be reported.
def atomic_save(json_settings_dictionary, json_settings_file_path_name):
    #Create a temp file in the same directory
    temp_dir = os.path.dirname(json_settings_file_path_name) or "."
    json_file_descriptor, temp_path = tempfile.mkstemp(dir=temp_dir, text=True)

    try:
        with os.fdopen(json_file_descriptor, "w", encoding="utf-8") as f:           
            #Write the default values found in "json_settings_dictionary" in the empty JSON file, 
            #with four space indentations to make it more human-readable.
            #The "ensure_ascii" argument needs to be set to "False" to 
            #avoid having the accented characters (diacritics) escaped.
            json.dump(json_settings_dictionary, f, indent=4, ensure_ascii=False)
            #Ensure the data is flushed to hardware.
            f.flush()
            #"os.fsync(f.fileno())" is required to force the OS to physically commit
            #every bit of information to the hardware storage right now, preventing 
            #a situation where an empty file might be created if the computer crashed
            #before the OS finished waiting before committing the file to memory. 
            os.fsync(f.fileno())

        #Swap the files only if the temp file was successfully generated (Atomic security)
        os.replace(temp_path, json_settings_file_path_name)
    except Exception as e:
        #Clean up temp file if something goes wrong BEFORE the swap
        if os.path.exists(temp_path):
            os.unlink(temp_path)

        #The function "write_entry_in_error_log()" will write 
        #the full technical traceback error to the error log.
        write_entry_in_error_log()

        #The function "get_terminal_dimensions()" will return the number of columns 
        #and rows in the console, to allow to properly format the text and dividers.
        columns, lines = get_terminal_dimensions()

        print("\n" + "=" * columns)
        print("CRITICAL ERRROR ENCOUNTERED")
        print("\nDetails:", e)
        print("\n" + "=" * columns)

        #Exit with error code
        sys.exit(1)

#The "clear_screen()" function will clear the CLI screen
#using the appropriate command depending on the operating system.
def clear_screen():
    #'nt' is for Windows, 'posix is for Linux/Raspberry Pi/macOS (else statement)
    os.system('cls' if os.name == 'nt' else 'clear')

#The Signal Interrupt (SIGINT) handler will
#call the "signal_interrupt_signal_handler()" function 
#when the user presses on CTRL + C to exit the app.

#The function "signal_interrupt_signal_handler()" will call
#"sys.exit(0)" to exit the program normally.
def signal_interrupt_signal_handler(sig, frame):
    sys.exit(0)

#The function "write_entry_in_error_log()" will write 
#the full technical traceback error to the error log.
def write_entry_in_error_log():
    with open("ERROR LOG.txt", "a", encoding="utf-8") as error_log:
        error_log.write(f"\n--- Error at {datetime.now()} ---\n")
        traceback.print_exc(file=error_log)

#The function "textwrap_action_strings_in_menu_action_dict()", which takes in 
#a menu action dictionary comprised of one character keys and values made up
#of a three-member tuple (action string, function, function arguments).
#The action strings ("value[0]") will be textwrapped and the modified
#dictionary will be returned.
def textwrap_action_strings_in_menu_action_dict(menu_action_dict):

    #The function "get_terminal_dimensions()" will return the number of columns 
    #and rows in the console, to allow to properly format the text and dividers.
    columns, lines = get_terminal_dimensions()

    for key, value in menu_action_dict.items():
        value[0] = textwrap.fill(value[0], columns)
    return menu_action_dict

#The function "quit_function()" will call
#"sys.exit()" with the exit code "1" meaning
#"success".
def quit_function():
    sys.exit(1)

#The function "back_to_main_menu_function()"
#will set the Boolean flags "is_in_submenu" and 
#"is_in_sub_submenu" to "False", which will break the submenu
#"while" loops and return to the main menu.
def back_to_main_menu_function(json_settings_dictionary):
    global is_in_submenu 
    global is_in_sub_submenu
    global is_in_sub_sub_submenu
    is_in_submenu = False
    is_in_sub_submenu = False
    is_in_sub_sub_submenu = False    
    return json_settings_dictionary

def back_to_submenu_function(json_settings_dictionary):
    global is_in_sub_submenu
    is_in_sub_submenu = False  
    return json_settings_dictionary

#The "invalid_menu_choice()" function will be called when the
#user enters invalid input in one of the functions called by
#the "run_menu()" function.
def invalid_menu_choice(json_settings_dictionary):
    input("\nInvalid choice, press any key to continue.")
    return json_settings_dictionary

#The function "run_menu" will retrieve and call the function
#at the appropriate choice key in the "menu_actions_dict"
def run_menu(menu_actions_dict, json_settings_dictionary):

    for key, (label, _, _) in menu_actions_dict.items():
        print(f"[{key}] {label}")

    choice = input("\nSelect an option: ").strip().lower()

    #In case the user just pressed "Enter",
    #"json_settings_dictionary" will be returned
    #(no action, this will avoid an error message).
    if choice == "":
        return json_settings_dictionary

    #If you can successfully access the "menu_actions_dict" dictionary
    #with the value of "choice", you then have access to the tuple containing
    #(function label, function, args). Indexing the tuple at the position one
    #gives the function itself, and indexing it at the position 2 gives you the
    #arguments for that function as a list, which must be unpacked with the "*" operator. 
    nested_list = menu_actions_dict.get(choice, [None, invalid_menu_choice, (json_settings_dictionary,)]) 
    return nested_list[1](*nested_list[2])

#The "reset_to_default_setting()" function will reset the setting to its default value
#found while accessing the value of the "json_default_settings_dictionary" dictionary 
#with the key "setting_label_key".
def reset_to_default_setting(setting_label_key, json_settings_dictionary, 
json_default_settings_dictionary, json_settings_file_path_name):
    json_settings_dictionary[setting_label_key] = json_default_settings_dictionary[setting_label_key]
    #The function "atomic_save()" will create a temporary JSON file with the updated changes.
    #If the files is created successfully, then the files will be swapped. If a problem is 
    #encountered, the temp file will be unlinked and an error log will be reported.
    atomic_save(json_settings_dictionary, json_settings_file_path_name)   
    return json_settings_dictionary

#The "toggle_boolean_setting()" function will set the Boolean setting found while accessing
#the "json_settings_dictionary" dictionary with the key "setting_label_key" to the opposite
#value of the current setting ("True" if the current setting is "False" and vice-versa). 
def toggle_boolean_setting(setting_label_key, json_settings_dictionary, 
json_settings_file_path_name):
    if json_settings_dictionary[setting_label_key]:
        json_settings_dictionary[setting_label_key] = False
    else:
        json_settings_dictionary[setting_label_key] = True 
    #The function "atomic_save()" will create a temporary JSON file with the updated changes.
    #If the files is created successfully, then the files will be swapped. If a problem is 
    #encountered, the temp file will be unlinked and an error log will be reported.
    atomic_save(json_settings_dictionary, json_settings_file_path_name)    
    return json_settings_dictionary

#The "set_numeric_setting()" function will set the value of the setting found while accessing
#the "json_settings_dictionary" dictionary with the key "setting_label_key" to the provided
#value ("setting_value"). 
def set_numeric_setting(setting_value, setting_label_key, json_settings_dictionary, 
json_settings_file_path_name):
    json_settings_dictionary[setting_label_key] = setting_value
    #The function "atomic_save()" will create a temporary JSON file with the updated changes.
    #If the files is created successfully, then the files will be swapped. If a problem is 
    #encountered, the temp file will be unlinked and an error log will be reported.
    atomic_save(json_settings_dictionary, json_settings_file_path_name)   
    return json_settings_dictionary

#The function "return_file_name_suffix_integer()" will extract any sequences 
#of one or more digit characters preceding the ".jpg" file extension and return 
#their integer-casted value. If there were no such digit sequences in the file name,
#then the function will return zero, as the file name must then be the first file 
#name without a numbered suffix ("my_file-.jpg" vs "my_file-0001.jpg").
#This will allow the "sorted()" method to sort padded 
#(e.g., "my_file-0001.jpg") or non-padded (e.g., "my_file-1") file names,
#provided that the numbering pattern is uniform throughout the files.
#This will prevent "my_file-10.jpg" from appearing before "my_file-2.jpg"
#in the sorted list.
def return_file_name_suffix_integer(file_name):
    digit_string_list = re.findall(r"([\d]+).jpg$", file_name)
    if digit_string_list != []:
        return int(digit_string_list[0])
    else:
        return 0
    
#If the tilt rotation angle (in degrees) isn't equal to zero, meaning that there was a tilt 
#angle, then the "x,y" coordinates of the center of the black squares will be updated using 
#the "get_new_point_coordinates_after_rotation()" function, which does the matrix multiplication 
#between the [2x3] rotation matrix around the center of the canvas, obtained by the 
#"cv2.getRotationMatrix2D" method, and the [x, y, 1]T [1x3] matrix, where T means 
#the transposed matrix ([3x1] instead of [1x3]).          
def get_point_new_coordinates_after_rotation(x, y, cols, rows, angle_degrees):
    #Rotate the image according to OpenCV's documentation,
    #where cols-1 and rows-1 are the coordinate limits (zero-indexed)

    #1. Generate the original rotation matrix around the true center, 
    #where clockwise rotations have a negative angle in mathematics
    
    M = cv2.getRotationMatrix2D(((cols-1)/2.0, (rows-1)/2.0), angle_degrees, 1.0)
    
    #The new coordinates are obtained by matrix multiplication of the 
    #rotation matrix M by [[x], [y], [1]] with a shape (3, 1), according 
    #to the following link: https://docs.opencv.org/2.4.13.7/doc/tutorials/imgproc/imgtrans/warp_affine.html.
    new_coordinates = np.matmul(M, np.array([x, y, 1]).reshape((3, 1)))

    #The "x" and "y" coordinates are obtained by accessing the indices 
    #zero and one of the [2x1] matrix "new_coordinates", respectively,
    #followed by accessing the matrix element (last "[0]").
    return round(new_coordinates[0][0]), round(new_coordinates[1][0])

#The function "rotate_image()" will rotate the "img"
#numpy array using the "getRotationMatrix2D()" and 
#"warpAffine()" OpenCV methods. 
def rotate_image(img, cols, rows, angle_degrees):
    #Rotate the image according to OpenCV's documentation,
    #where cols-1 and rows-1 are the coordinate limits (zero-indexed)

    #1. Generate the original rotation matrix around the true center, 
    #where clockwise rotations have a negative angle in mathematics
    M = cv2.getRotationMatrix2D(((cols-1)/2.0, (rows-1)/2.0), angle_degrees, 1.0)

    #3. The "warpAffine()" method will apply the rotation transformation to every pixel 
    #of the image. "BORDER_CONSTANT" will fill newly exposed background area with white (255,255,255).
    #"INTER_CUBIC" will allow better results with floating point rotation angles.
    img = cv2.warpAffine(img, M, (cols, rows),  
        borderMode=cv2.BORDER_CONSTANT, borderValue=(255,255,255),
        flags=cv2.INTER_CUBIC)

    return img

#The function "find_black_squares()" will locate the coordinates 
#of the black squares at the upper corners of the pages and calculate 
#the tilt angle and printing rescaling in order to properly segment 
#the grid cells in the "segment_scan()" function. 
def find_black_squares(
    scan_image,
    excluded_border_pixels,
    bottom_y_coordinate_for_scanning_for_black_squares,
    scan_dpi_correction_factor,
    horizontal_pixel_distance_between_center_of_the_black_squares_template):

    #The height and width of the image are stored in 
    #the "rows" and "cols" variables, respectively.
    rows=scan_image.shape[0]
    cols=scan_image.shape[1]

    #The image's numpy array is filtered using the np.where() function to convert pixels
    #lighter than 100 on the grayscale scale to 0 and darker pixels to 1. The rows are added up
    #(summation along the 1 axis) to determine how many non-white pixels there are for a given
    #y coordinate. The same is done for the columns, with a summation along the 0 axis.
    #The first 25 pixels from the edges of the image ("excluded_border_pixels") are 
    #skipped over in order to avoid shadows along these scan edges. The horizontal 
    #center of the page ("round(cols/2)") is used as a right threshold for the 
    #area where the left square is detected, as both squares are located in 
    #the upper outer edges of the page.    
    image_filtered = np.where(scan_image>100, 0, 1)

    y_pixels_left_square = np.sum(image_filtered[excluded_border_pixels:bottom_y_coordinate_for_scanning_for_black_squares,
    excluded_border_pixels:round(cols/2)], axis=1)

    x_pixels_left_square = np.sum(image_filtered[excluded_border_pixels:bottom_y_coordinate_for_scanning_for_black_squares,
    excluded_border_pixels:round(cols/2)], axis=0)

    #Only the "y" pixels where there are more than 10 "x" pixels under a grayscale value of 100
    #(which amounts to "0.2*black_square_side_dimension_in_template * scan_dpi_correction_factor"
    #when factoring in the dpi resolution correction factor) are retained in "y_pixels_left_square". 
    #The difference between the index of the first and last "y" pixels meeting these requirements 
    #will give the height of the square: (y_pixels_left_square[-1]-y_pixels_left_square[0])
    y_pixels_left_square = np.where(y_pixels_left_square > 0.2*black_square_side_dimension_in_template * scan_dpi_correction_factor)[0]

    #In order to reach the center of the square on the "y" axis, we have to add the amount of pixels needed
    #to reach the topmost coordinate of the "image_filtered" slicing used in the "np.sum()" operation
    #("excluded_border_pixels"), then add the amount of pixels within that slice to reach the topmost 
    #side of the square (y_pixels_left_square[0]), and finally add the half-height of the square
    #(y_pixels_left_square[-1]-y_pixels_left_square[0])/2).
    y_center_left_square = round(excluded_border_pixels + y_pixels_left_square[0] + (y_pixels_left_square[-1]-y_pixels_left_square[0])/2)

    x_pixels_left_square = np.where(x_pixels_left_square > 0.2*black_square_side_dimension_in_template * scan_dpi_correction_factor)[0]

    #In order to reach the center of the square on the "x" axis, we have to add the amount of pixels needed
    #to reach the leftmost coordinate of the "image_filtered" slicing used in the "np.sum()" operation
    #("excluded_border_pixels"), then add the amount of pixels within that slice to reach the leftmost 
    #vertical side of the square (x_pixels_left_square[0]), and finally add the half-width of
    #the square (x_pixels_left_square[-1]-x_pixels_left_square[0])/2).
    x_center_left_square = round(excluded_border_pixels + x_pixels_left_square[0] + (x_pixels_left_square[-1]-x_pixels_left_square[0])/2)

    #The equivalent code to the one above is used for the black square in the top right corner.  
    y_pixels_right_square = np.sum(image_filtered[excluded_border_pixels:bottom_y_coordinate_for_scanning_for_black_squares,
    round(cols/2) + 1: cols - excluded_border_pixels], axis=1)

    x_pixels_right_square =  np.sum(image_filtered[excluded_border_pixels:bottom_y_coordinate_for_scanning_for_black_squares,
    round(cols/2) + 1: cols - excluded_border_pixels], axis=0)

    y_pixels_right_square = np.where(y_pixels_right_square > 0.2*black_square_side_dimension_in_template * scan_dpi_correction_factor)[0]

    y_center_right_square = round(excluded_border_pixels + y_pixels_right_square[0] + (y_pixels_right_square[-1]-y_pixels_right_square[0])/2)

    x_pixels_right_square = np.where(x_pixels_right_square > 0.2*black_square_side_dimension_in_template * scan_dpi_correction_factor)[0]

    #In order to reach the center of the square on the "x" axis, we have to add the amount
    #of pixels needed to reach the leftmost coordinate of the "image_filtered" slicing used
    #in the "np.sum()" operation ("round(cols/2 + 1"), then add the amount of pixels
    #within that slice to reach the leftmost vertical side of the square
    #("x_pixels_right_square[0]"), and finally add the half-width of
    #the square (x_pixels_right_square[-1]-x_pixels_right_square[0])/2).
    x_center_right_square = round(cols/2 + 1 + x_pixels_right_square[0] + (x_pixels_right_square[-1]-x_pixels_right_square[0])/2)

    #The slope (delta y/ deltax) of the line connecting center of the two corner squares is 
    #calculated and will be used to determine the angle used in rotating the canvas and 
    #calculated the corrected "x, y" coordinates for the center of the black squares 
    #when accounted for the rotation around the center of the canvas.

    #If the two dots represent the center coordinate of both squares in the tilted image: 
    #       delta x
    #  .------------------  
    #                    | delta y
    #                    .  
    #Then the tangent of the tilt angle theta of the smallest 
    #angle of the right angle triangle would be equal to:
    #tan theta = delta y / delta x
    #theta = arctan(delta y / delta x)
    center_of_black_squares_delta_y = (y_center_right_square - y_center_left_square)
    center_of_black_squares_delta_x = (x_center_right_square-x_center_left_square)
    tilt_angle_radians = np.arctan2(center_of_black_squares_delta_y, center_of_black_squares_delta_x)
    tilt_angle_degrees = np.rad2deg(tilt_angle_radians)

    #If the tilt rotation angle (in degrees) isn't equal to zero, meaning that there was a tilt 
    #angle, then the "x,y" coordinates of the center of the black squares will be updated using 
    #the "get_new_point_coordinates_after_rotation()" function, which does the matrix multiplication 
    #between the [2x3] rotation matrix around the center of the canvas, obtained by the 
    #"cv2.getRotationMatrix2D" method, and the [x, y, 1]T [1x3] matrix, where T means 
    #the transposed matrix ([3x1] instead of [1x3]).  
    if tilt_angle_degrees != 0:
        x_center_left_square, y_center_left_square = get_point_new_coordinates_after_rotation(x_center_left_square, y_center_left_square, cols, rows, tilt_angle_degrees)
        x_center_right_square, y_center_right_square = get_point_new_coordinates_after_rotation(x_center_right_square, y_center_right_square, cols, rows, tilt_angle_degrees)

    #The scaling factor is calculated with the updated values of "x_center_right_square" and 
    #"x_center_left_square" (if applicable), by dividing the difference between these by the 
    #original pixel horizontal distance between these points in the original template at 300 dpi,
    #times the "scan_dpi_correction_factor" to factor in the scan resolution when calculating the 
    #scaling factor only due to rescaling when printing the page.
    print_scaling_factor = ((x_center_right_square - x_center_left_square)/  
        (horizontal_pixel_distance_between_center_of_the_black_squares_template * scan_dpi_correction_factor))

    return (print_scaling_factor, x_center_left_square, y_center_left_square, cols, rows, tilt_angle_degrees, 
        x_pixels_left_square[0], x_pixels_left_square[-1], y_pixels_left_square[0], y_pixels_left_square[-1],
        x_pixels_right_square[0], x_pixels_right_square[-1], y_pixels_right_square[0], y_pixels_right_square[-1])

#The function "segment_scan()" will use the coordinates of the black squares 
#obtained from the "find_black_squares()" function to populate the list of 
#Braille cell grid "x, y" coordinates of the slicing area at the center of each 
#grid cell "list_of_x_y_cell_segmentation_coordinates".
def segment_scan(scan_image,
    scan_dpi_correction_factor,
    print_scaling_factor, 
    x_center_left_square, 
    y_center_left_square, 
    vertical_pixel_distance_between_center_of_the_black_squares_and_top_of_grid_template,
    is_A4_format_selected,
    page_numbers_font):

    #The left "x" coordinate of the first cell of the Braille cell grid is calculated by 
    #subtracting half the black square dimension (corrected for scan dpi resolution
    #and print scaling) from the center "x" coordinate of the left black square.
    left_x_first_cell = round(x_center_left_square - 
        (black_square_side_dimension_in_template * scan_dpi_correction_factor * print_scaling_factor)/2)
    #The top "y" coordinate of the first cell of the Braille cell grid is calculated by 
    #adding the value of "vertical_pixel_distance_between_center_of_the_black_squares_and_top_of_grid_template",
    #(corrected for scan dpi resolution and print scaling) to the center "y" coordinate of the left black square.
    top_y_first_cell = round(y_center_left_square + 
        vertical_pixel_distance_between_center_of_the_black_squares_and_top_of_grid_template * 
        scan_dpi_correction_factor * print_scaling_factor)    

    #The Braille cell's corrected dimensions for the scan dpi resolution and the print scaling factor 
    #are calculated by multiplying its original dimensions in the template at 300 dpi by 
    #"scan_dpi_correction_factor" and "print_scaling_factor", respectively.
    corrected_braille_cell_width = round(braille_cell_width * scan_dpi_correction_factor * print_scaling_factor)
    corrected_braille_cell_height = round(braille_cell_height * scan_dpi_correction_factor * print_scaling_factor)
    
    #The values of "corrected_braille_cell_width_width_horizontal_spacer" and "corrected_braille_cell_height_with_vertical_spacer"
    #represent the corrected width and height of the Braille cells when including the horizontal and vertical spacers between cells,
    #respectively. These need to remain in a floating point format (not rounded), as they will be used to precisely calculate 
    #the segmentation coordinates from the top-left coordinate of the Braille cell grid.
    corrected_braille_cell_width_width_horizontal_spacer = ((braille_cell_width + horizontal_spacer_between_braille_cells) * scan_dpi_correction_factor * print_scaling_factor)
    corrected_braille_cell_height_with_vertical_spacer = ((braille_cell_height + vertical_spacer_between_braille_cells) * scan_dpi_correction_factor * print_scaling_factor)
    
    #The function "get_number_of_braille_cells_in_grid_width_and_height()" will return 
    #the number of Braille cells in each row of the grid, and the number of Braille cells 
    #in each column of the grid, which depends on whether the pages were printed in US Letter 
    #or A4 format.
    number_of_braille_cells_per_grid_row, number_of_braille_cells_per_grid_column = get_number_of_braille_cells_in_grid_width_and_height(is_A4_format_selected)
    
    #The following nested "for" loops will loop over each row of the Braille cell grid (outer "i" loop)
    #and then over each cell (columns) of each of these rows (inner "j" loop) and populate the nested 
    #list of cell segmentation coordinates "list_of_x_y_cell_segmentation_coordinates". 

    #The nested list of the cell segmentation coordinates 
    #"list_of_x_y_cell_segmentation_coordinates" has the following structure: 
    #[[[[(left_x_1, top_y_1), (right_x_1, bottom_y_1)], [(left_x_2, top_y_2), (right_x_2, bottom_y_2)], ... , [(left_x_n, top_y_n), (right_x_n, bottom_y_n)]],    #row 1, scan 1
    # [[(left_x_1, top_y_1), (right_x_1, bottom_y_1)], [(left_x_2, top_y_2), (right_x_2, bottom_y_2)], ... , [(left_x_n, top_y_n), (right_x_n, bottom_y_n)]],     #row 2, scan 1
    # [[(left_x_1, top_y_1), (right_x_1, bottom_y_1)], [(left_x_2, top_y_2), (right_x_2, bottom_y_2)], ... , [(left_x_n, top_y_n), (right_x_n, bottom_y_n)]]],    #row n, scan 1

    # [[[(left_x_1, top_y_1), (right_x_1, bottom_y_1)], [(left_x_2, top_y_2), (right_x_2, bottom_y_2)], ... , [(left_x_n, top_y_n), (right_x_n, bottom_y_n)]],    #row 1, scan 2
    # [[(left_x_1, top_y_1), (right_x_1, bottom_y_1)], [(left_x_2, top_y_2), (right_x_2, bottom_y_2)], ... , [(left_x_n, top_y_n), (right_x_n, bottom_y_n)]],     #row 2, scan 2
    # [[(left_x_1, top_y_1), (right_x_1, bottom_y_1)], [(left_x_2, top_y_2), (right_x_2, bottom_y_2)], ... , [(left_x_n, top_y_n), (right_x_n, bottom_y_n)]]]]    #row n, scan 2
    list_of_x_y_cell_segmentation_coordinates = []
    #The value of "current_y" is initialized to the top "y" coordinate 
    #of the first cell in the Braille cell grid, and will be incremented by 
    #the value of "corrected_cell_dimension" upon reaching the last 
    #pixel of every line.
    current_y = top_y_first_cell
    cumulative_height_cell_index = 0
    for i in range(number_of_braille_cells_per_grid_column):
        #The value of "current_x" is reinitialized to the left "x" coordinate 
        #of the first cell in the Braille cell grid at the start of every new line, 
        #and will be incremented by the value of "corrected_cell_dimension" 
        #at every iteration of the inner "for" loop that travels through 
        #each cell of the given row at the index "i".
        current_x = left_x_first_cell
        cumulative_width_cell_index = 0
        #At the start of every new row of cells, a new empty list is 
        #appended to the current scan at the last index of the list 
        #"list_of_x_y_cell_segmentation_coordinates" to represent 
        #the start of the new row being iterated over in the 
        #inner "for" loop.
        list_of_x_y_cell_segmentation_coordinates.append([])
        for j in range(number_of_braille_cells_per_grid_row):
                       
            #The left "x" coordinate of the current braille cell is calculated by 
            #adding the product of the cell index "j" in the current row by the 
            #floating point (not rounded) value of the width of the Braille
            #cell, including the horizontal spacer between cells, which has 
            #been corrected for the printing scaling factor ("print_scaling_factor")
            #and the scan resolution correction factor ("scan_dpi_correction_factor").
            left_x = round(left_x_first_cell + j*corrected_braille_cell_width_width_horizontal_spacer)
            #The right "x" coordinate of the slice area is calculated by 
            #adding the corrected width of the Braille cell to its left 
            #"x" coordinate.
            right_x = left_x + corrected_braille_cell_width
            
            #The top "y" coordinate of the current braille cell is calculated by 
            #adding the product of the cell index "i" in the current column by the 
            #floating point (not rounded) value of the height of the Braille
            #cell, including the vertical spacer between cells, which has 
            #been corrected for the printing scaling factor ("print_scaling_factor")
            #and the scan resolution correction factor ("scan_dpi_correction_factor").
            top_y = round(top_y_first_cell + i*corrected_braille_cell_height_with_vertical_spacer)
            #The bottom "y" coordinate of the slice area is calculated by 
            #adding the corrected height of the Braille cell to its top 
            #"y" coordinate.
            bottom_y = top_y + corrected_braille_cell_height
            
            #The current top-left and bottom-right corners of the 
            #current Braille cell are appended at the end of the 
            #sublist corresponding to the current row of Braille cells.
            list_of_x_y_cell_segmentation_coordinates[-1].append(
            [(left_x, top_y), (right_x, bottom_y)])

            #If the current cell isn't the last one in the current row of the Braille cell grid and it also 
            #isn't the last column in the grid, meaning that there are remaining Braille cells
            #to be processed on the current row, then the "current_x" value will be incremented by 
            #the value of "corrected_cell_dimension" and the cumulative with cell index will be 
            #incremented by one to move on to the next cell to the right.
            if (cumulative_width_cell_index < number_of_braille_cells_per_grid_row - 1):
               cumulative_width_cell_index += 1
            #Otherwise, the code will increment the value of "current_y" by the value of 
            #"corrected_cell_dimension" and the cumulative height cell index will be 
            #incremented by one, provided that the current row isn't the last one in 
            #the Braille cell grid nor the pixel art canvas, in which case the value of 
            #"list_of_x_y_cell_segmentation_coordinates" will be returned instead,
            #as there are no more rows to be processed on this scan.
            else:
                if (cumulative_height_cell_index == number_of_braille_cells_per_grid_column - 1):
                    return list_of_x_y_cell_segmentation_coordinates 
                cumulative_height_cell_index += 1
                break

#The function "find_squares_and_segment_scan()" will first find the
#coordinates of the black squares by calling the "find_black_squares()"
#function. The canvas will be rotated if a tilt was detected, and then 
#the slicing area in each square cell of the Braille cell grid will be appended 
#to the "list_of_x_y_cell_segmentation_coordinates" list in the "segment_scan()"
#function. Finally, the segmentation results will be drawn onto a copy of the scans 
#to convey the results to the user.
def find_squares_and_segment_scan(
    scan_image,
    JPEG_file_name,
    scans_folder_path,
    excluded_border_pixels, 
    bottom_y_coordinate_for_scanning_for_black_squares,
    template_pixel_width_at_300_dpi,
    scan_dpi_correction_factor,
    horizontal_pixel_distance_between_center_of_the_black_squares_template,
    vertical_pixel_distance_between_center_of_the_black_squares_and_top_of_grid_template,
    brightness_level,
    contrast_level,
    paper_color_filter_threshold,
    is_A4_format_selected,
    page_numbers_font):       

    #The function "find_black_squares()" will locate the coordinates 
    #of the black squares at the upper corners of the pages and calculate 
    #the tilt angle and printing rescaling in order to properly segment 
    #the grid cells in the "segment_scan()" function. 
    (print_scaling_factor, x_center_left_square, y_center_left_square, cols, rows, 
    tilt_angle_degrees, left_x_left_square, right_x_left_square, top_y_left_square, bottom_y_left_square,
    left_x_right_square, right_x_right_square, top_y_right_square, bottom_y_right_square) = find_black_squares(
            scan_image,
            excluded_border_pixels,
            bottom_y_coordinate_for_scanning_for_black_squares,
            scan_dpi_correction_factor,
            horizontal_pixel_distance_between_center_of_the_black_squares_template      
            )

    #If the value of "tilt_angle_degrees" isn't zero, meaning that the 
    #canvas needs to be rotated to correct the tilt, then the "if" 
    #statement below will run.
    if tilt_angle_degrees != 0:

        #The slice coordinates for the pixels at the center of the page 
        #(excluding those from the left, right, top and bottom margins)
        #are stored in the variable "slice_center_of_page" through the
        #use of the NumPy "np.s_" indexing routine.
        slice_center_of_page = np.s_[
            excluded_border_pixels : rows - excluded_border_pixels,
            excluded_border_pixels : cols - excluded_border_pixels]

        #Select everything except the center of the page by
        #creating a Boolean mask initialized to "True" (1) in 
        #every position.
        spatial_mask_margins_of_page = np.ones(scan_image.shape, dtype = bool)
        #Set the values of the indices in the center of the page
        #to "False".
        spatial_mask_margins_of_page[slice_center_of_page] = False

        #A new array filled with light gray pixels ("rgb(200, 200, 200)")
        #will be used to replace all pixels found in the excluded margin 
        #of the unrotated image with light gray pixels that will not interfere 
        #with the detection of the black squares, as the grayscale threshold 
        #for the detection of the black squares is 100 (vs 200). This way,
        #the user will know whether the image was rotated, and which pixels 
        #in the excluded border were lost.
        light_gray_array = np.full_like(scan_image, [200])
        #The "scan_image" is sliced to replace the margins by 
        #the corresponding pixels in the light gray array.
        scan_image[spatial_mask_margins_of_page] = light_gray_array[spatial_mask_margins_of_page]

        #The function "rotate_image()" will rotate the "img"
        #numpy array using the "getRotationMatrix2D()" and 
        #"warpAffine()" OpenCV methods. 
        scan_image = rotate_image(scan_image, cols, rows, tilt_angle_degrees)
        
        #The function "find_black_squares()" will locate the coordinates 
        #of the black squares at the upper corners of the pages and calculate 
        #the tilt angle and printing rescaling in order to properly segment 
        #the grid cells in the "segment_scan()" function. 

        #The function is called once again to locate the 
        #black squares in the rotated canvas.
        (print_scaling_factor, x_center_left_square, y_center_left_square, cols, rows, 
        tilt_angle_degrees, left_x_left_square, right_x_left_square, top_y_left_square, bottom_y_left_square,
        left_x_right_square, right_x_right_square, top_y_right_square, bottom_y_right_square) = find_black_squares(
            scan_image,
            excluded_border_pixels,
            bottom_y_coordinate_for_scanning_for_black_squares,
            scan_dpi_correction_factor,
            horizontal_pixel_distance_between_center_of_the_black_squares_template      
            )

    #In order to give as much headspace above the darkest hue to separate 
    #the darkest gray, lighter gray and paper color during the contrast step,
    #it is recommended to bring the brightness level down such that the darkest 
    #hue has a RGB value slightly above true black "rgb(0, 0, 0)" (to avoid 
    #overly darkening the image and reducing the spread between the dark and 
    #light gray colors). When scanning the images drawn with HB lead at the 
    #normal (+0) lightness setting, a brightness level setting of -50 seemed 
    #optimal.
    if brightness_level != 0:
        scan_image = np.clip(scan_image.astype(np.float32) + brightness_level, 0, 255).astype(np.uint8)

    #Possible values to increase contrast: >1 to about 3
    #A contrast level of 1.1-1.2 seemed optimal in increasing 
    #the gap between the darkest gray, the lighter gray and 
    #the page color, after bringing the brightness down by 
    #about 50 to bring the darkest gray close to zero (thus 
    #creating more headspace to spread out the colors).
    if contrast_level != 1 and contrast_level >= 0:
        #In order to change the contrast without affecting the overall brightness, 
        #we need to scale the pixel values around a midpoint (128 for 8-bit images 
        #with values comprised between 0-255). This pushes light pixels closer to 
        #white (255) and dark pixels closer to black (0).
        midpoint = 128.0
        scan_image = np.clip(midpoint + (scan_image.astype(np.float32) - midpoint) * contrast_level, 0, 255).astype(np.uint8)

    #Apply a cutoff value that is equal to or slightly lower than the 
    #average RGB value for the page color, after the brightness and contrast 
    #adjustments have been made. This way, the white page color will be set 
    #to 255 and will be much lighter than the darkened light HB lead strokes. 
    #In my case, a cutoff value of 210 worked well.
    if paper_color_filter_threshold != 255:
        scan_image = np.where(scan_image > paper_color_filter_threshold, 245, scan_image)

    #The nested list of the cell segmentation coordinates 
    #"list_of_x_y_cell_segmentation_coordinates" has the following structure: 
    #[[[[(left_x_1, top_y_1), (right_x_1, bottom_y_1)], [(left_x_2, top_y_2), (right_x_2, bottom_y_2)], ... , [(left_x_n, top_y_n), (right_x_n, bottom_y_n)]],    #row 1, scan 1
    # [[(left_x_1, top_y_1), (right_x_1, bottom_y_1)], [(left_x_2, top_y_2), (right_x_2, bottom_y_2)], ... , [(left_x_n, top_y_n), (right_x_n, bottom_y_n)]],     #row 2, scan 1
    # [[(left_x_1, top_y_1), (right_x_1, bottom_y_1)], [(left_x_2, top_y_2), (right_x_2, bottom_y_2)], ... , [(left_x_n, top_y_n), (right_x_n, bottom_y_n)]]],    #row n, scan 1

    # [[[(left_x_1, top_y_1), (right_x_1, bottom_y_1)], [(left_x_2, top_y_2), (right_x_2, bottom_y_2)], ... , [(left_x_n, top_y_n), (right_x_n, bottom_y_n)]],    #row 1, scan 2
    # [[(left_x_1, top_y_1), (right_x_1, bottom_y_1)], [(left_x_2, top_y_2), (right_x_2, bottom_y_2)], ... , [(left_x_n, top_y_n), (right_x_n, bottom_y_n)]],     #row 2, scan 2
    # [[(left_x_1, top_y_1), (right_x_1, bottom_y_1)], [(left_x_2, top_y_2), (right_x_2, bottom_y_2)], ... , [(left_x_n, top_y_n), (right_x_n, bottom_y_n)]]]]    #row n, scan 2

    #The function "segment_scan()" will use the coordinates of the black squares 
    #obtained from the "find_black_squares()" function to populate the list of 
    #Braille cell grid "x, y" coordinates of the slicing area at the center of each 
    #grid cell "list_of_x_y_cell_segmentation_coordinates".
    list_of_x_y_cell_segmentation_coordinates = segment_scan(
        scan_image,
        scan_dpi_correction_factor,
        print_scaling_factor, 
        x_center_left_square, 
        y_center_left_square,         
        vertical_pixel_distance_between_center_of_the_black_squares_and_top_of_grid_template,
        is_A4_format_selected,
        page_numbers_font)
   
    #A RGB NumPy array is generated through a depth wise stack operation,
    #thus allowing the colored rectangles to be visible.
    scan_image_copy = np.dstack((scan_image, scan_image, scan_image))
    
    #Left black square: A red rectangle is 
    #drawn so as to outline the black square
    cv2.rectangle(scan_image_copy, 
    (left_x_left_square + excluded_border_pixels, top_y_left_square + excluded_border_pixels), 
    (right_x_left_square + excluded_border_pixels, bottom_y_left_square + excluded_border_pixels), 
    (0,0,255),
    3)

    #Left black square: A blue rectangle is drawn so as to outline the
    #slicing region of the original "image_filtered" for the "np.sum" operation
    cv2.rectangle(scan_image_copy, 
    (excluded_border_pixels, excluded_border_pixels), 
    (round(cols/2), bottom_y_coordinate_for_scanning_for_black_squares), 
    (255,0,0),
    3)

    #Right black square: A red rectangle is 
    #drawn so as to outline the black square
    cv2.rectangle(scan_image_copy, 
    (left_x_right_square + round(cols/2) + 1, top_y_right_square + excluded_border_pixels), 
    (right_x_right_square + round(cols/2) + 1, bottom_y_right_square + excluded_border_pixels), 
    (0,0,255),
    3)

    #Right black square: A blue rectangle is drawn so as to outline the
    #slicing region of the original "image_filtered" for the "np.sum" operation
    cv2.rectangle(scan_image_copy, 
    (round(cols/2) + 1, excluded_border_pixels), 
    (cols-excluded_border_pixels, bottom_y_coordinate_for_scanning_for_black_squares), 
    (255,0,0),
    3)
    
    #A green square is drawn in the middle of every cell of 
    #the current scan being processed at the last index of 
    #the list "list_of_x_y_cell_segmentation_coordinates" to 
    #indicate the area where the colored pixel information 
    #will be extracted.
    for line in list_of_x_y_cell_segmentation_coordinates:
        for cell in line:
            cv2.rectangle(scan_image_copy, 
            cell[0], 
            cell[1], 
            (0,255,0),
            2)

    JPEG_images_with_rectangles_folder_name = "JPEG images with rectangles"    
    if not os.path.exists(os.path.join(scans_folder_path, JPEG_images_with_rectangles_folder_name)):
        os.makedirs(os.path.join(scans_folder_path, JPEG_images_with_rectangles_folder_name))

    (cv2.imwrite(os.path.join(scans_folder_path, JPEG_images_with_rectangles_folder_name, JPEG_file_name.removesuffix(".jpg") +
    ' (segmentation results).jpg'), scan_image_copy))

    return list_of_x_y_cell_segmentation_coordinates, scan_image


#The function "get_braille_subcell_average_grayscale_values()" will cycle through every
#Braille cell of every nested list in "list_of_x_y_cell_segmentation_coordinates" representing 
#the different rows on the notebook page scan and split it further into six square subcells 
#where the dots may be present. It will then calculate the average grayscale value for each 
#subcell within a Braille cell and return a nested list of the results in the following 
#format: [[[row_1_braille_cell_1_subcell_1, row_1_braille_cell_1_subcell_2, row_1_braille_cell_1_subcell_3, 
#       row_1_braille_cell_1_subcell_4, row_1_braille_cell_1_subcell_5, row_1_braille_cell_1_subcell_6], 
#
#       [row_1_braille_cell_2_subcell_1, row_1_braille_cell_2_subcell_2, row_1_braille_cell_2_subcell_3, 
#       row_1_braille_cell_2_subcell_4, row_1_braille_cell_2_subcell_5, row_1_braille_cell_2_subcell_6],

#       etc.. ]]
def get_braille_subcell_average_grayscale_values(scan_image, list_of_x_y_cell_segmentation_coordinates):
    
    list_of_braille_subcell_average_grayscale_values = []
    #Cycle through all of the rows of Braille cells in outer loop.
    for row in list_of_x_y_cell_segmentation_coordinates:
        list_of_braille_subcell_average_grayscale_values.append([])
        #Cycle through all of the Brille cells on any given row in the inner loop.
        for braille_cell in row:
            #The central "x" coordinate of the Braille cell is calculated by adding 
            #half the cell width ("(braille_cell[1][0] - braille_cell[0][0])/2") to the 
            #left "x" coordinate of the Braille cell.
            
            #The "[1]" in "braille_cell[1][0]" means the bottom-right "x,y" coordinates
            #of the Braille cell, whille the "[0]" designates the right "x" coordinate.
            middle_x = round(braille_cell[0][0] + (braille_cell[1][0] - braille_cell[0][0])/2)
        
            #The Braille cell needs to be divided into thirds on the vertical axis,
            #as there are three rows of two subcells (14, 25, and 36).
            third_of_cell_height = (braille_cell[1][1] - braille_cell[0][1])/3
            #The "y" coordinate of the first horizontal Braille cell divider 
            #is calculated by adding a third of the cell's height to the top 
            #"y" coordinate of the Braille cell.            
            first_horizontal_divider_y = round(braille_cell[0][1] + third_of_cell_height)
            #The "y" coordinate of the first horizontal Braille cell divider 
            #is calculated by adding two thirds of the cell's height to the top 
            #"y" coordinate of the Braille cell.
            second_horizontal_divider_y = round(braille_cell[0][1] + 2 * third_of_cell_height)
        
            #The slice coordinates for the pixels for each 
            #subcell corresponding to a dot's position in 
            #the Braille cell are obtained through
            #use of the NumPy "np.s_" indexing routine.
            
            #dot 1  dot 4
            #dot 2  dot 5
            #dot 3  dot 6
            slice_dot_1 = np.s_[
                braille_cell[0][1] : first_horizontal_divider_y,
                braille_cell[0][0] : middle_x]
                
            slice_dot_2 = np.s_[
                first_horizontal_divider_y : second_horizontal_divider_y,
                braille_cell[0][0] : middle_x]
                
            slice_dot_3 = np.s_[
                second_horizontal_divider_y : braille_cell[1][1],
                braille_cell[0][0] : middle_x]
                
            slice_dot_4 = np.s_[
                braille_cell[0][1] : first_horizontal_divider_y,
                middle_x : braille_cell[1][0]]
                
            slice_dot_5 = np.s_[
                first_horizontal_divider_y : second_horizontal_divider_y,
                middle_x : braille_cell[1][0]]
                
            slice_dot_6 = np.s_[
                second_horizontal_divider_y : braille_cell[1][1],
                middle_x : braille_cell[1][0]]
        
            
            list_of_slices = [slice_dot_1, slice_dot_2, slice_dot_3, slice_dot_4, slice_dot_5, slice_dot_6]
            
            #A new sublist is appended to the current row at index "-1" of 
            #"list_of_braille_subcell_average_grayscale_values" for the 
            #current Braille cell's six subcell average grayscale values.
            list_of_braille_subcell_average_grayscale_values[-1].append([])
            
            #Each subcell of the Braille cell (corresponding to the location 
            #of the dots 1, 2, 3, 4, 5, and 6 in that sequence) will be sliced 
            #using the corresponding "np.s_" object and the average grayscale
            #value for all pixels within that slice will be appended to the 
            #current Braille cell at the index "[-1][-1]" of 
            #"list_of_braille_subcell_average_grayscale_values", with 
            #the first "[-1]" designating the current row of Braille cells 
            #and the second "[-1]" indicating the current Braille cell on that row.
            for slice in list_of_slices:
                subcell_average_grayscale_value = np.average(scan_image[slice])
                list_of_braille_subcell_average_grayscale_values[-1][-1].append(subcell_average_grayscale_value)
    
    return list_of_braille_subcell_average_grayscale_values
 

#When the capitalization symbol indicator "⠠" is encountered, capitalization is
#applied only to the following letter. In this case, as capitalized letters begin
#every sentence and are thus so common, the ".upper()" method is applied to the letter
#instead of framing it with the RTF commands 'r"\caps"' and 'r"\caps0⠀"'. This
#step is done once all of the indicators for capitalization passages ("⠠⠠⠠") and
#words ("⠠⠠") have been dealt with.
def handle_braille_capitalization_symbols(ocr_string, uppercase_prefix_braille_character):
     
    capitalization_symbol_matches = re.finditer(uppercase_prefix_braille_character, ocr_string)
    capitalization_symbol_match_indices = [match.start() for match in capitalization_symbol_matches]

    for i in range(len(capitalization_symbol_match_indices)-1, -1, -1):
        letter_after_capitalization_symbol = ocr_string[capitalization_symbol_match_indices[i]+1].upper()
        if capitalization_symbol_match_indices[i] == 0:
            ocr_string = (letter_after_capitalization_symbol +
            ocr_string[capitalization_symbol_match_indices[i]+2:])
        elif capitalization_symbol_match_indices[i] == len(ocr_string)-2:
            ocr_string = (ocr_string[:capitalization_symbol_match_indices[i]]
             + letter_after_capitalization_symbol)
        elif capitalization_symbol_match_indices[i] < len(ocr_string)-2:
            ocr_string = (ocr_string[:capitalization_symbol_match_indices[i]]
            + letter_after_capitalization_symbol + ocr_string[capitalization_symbol_match_indices[i] + 2:])
    return ocr_string


#The function "get_opening_formatting_rtf_command_from_prolog()" will extract 
#the character style formatting information from the RTF prolog text file
#for the character style at the index "character_style_index" (e.g., "\cs4")
#and return them as a string.

#When modifying the character styles ("\csN", where N is the index of the character style) 
#of the RTF prolog text file "rtf_prolog.txt", it is important to keep them numbered as such:
#\cs4: Italics Character Style
#\cs5: Caps Character Style
#\cs6: Bold Character Style
#\cs7: Underline Character Style
#\cs8: Script Braille Formatting Indicator Character Style
#\cs9: Smallcaps Character Style

#Also, you must avoid including spaces between any formating commands and include a space after your 
#last formatting command, as in the following example:
#{\*\cs4\additive\f0\fs{default_body_font_size_half_points}\i \sbasedon3 Italics Character Style;}

#The reason for this is that the code procedurally extracts all of the formatting information 
#from these styles when applying character style information to the RTF file when processing 
#English language Braille.
def get_opening_formatting_rtf_command_from_prolog(character_style_index, rtf_prolog_text):     

    #Find any instances of "cs" plus the string form of the value of "character_style_index",
    #followed by a sequence of one or more characters differing from a closing curly bracket 
    #(which must be included twice to escape it in an f-string) and a closing curly bracket.
    character_style_regex_pattern = f"\\\\cs{character_style_index}[^}}]+}}"
    
    opening_italics_rtf_command_hits = re.findall(character_style_regex_pattern, rtf_prolog_text)
    #If there were no hits for the pattern in the string extracted from 
    #the "rtf_prolog.txt" file, then a similar search will be made in 
    #the "default_rtf_prolog_text" string instead.
    if not opening_italics_rtf_command_hits:
        opening_italics_rtf_command_hits = re.findall(character_style_regex_pattern, default_rtf_prolog_text) 
    #Any instances of "\additive" are removed, as they are only used in the stylesheet in the prolog.
    opening_formatting_rtf_command = re.sub(r"[ ]*\\additive[ ]*", "", opening_italics_rtf_command_hits[0])
    #The users were instructed to only include a space after the last character formatting RTF command
    #(e.g., "\i"), so selecting the first element of the split string at index zero will select 
    #all of the RTF formatting commands that apply to that character style, as they need to 
    #be used in the text as well. An opening curly bracket is added at the start of the 
    #resulting string and a space is added after the last formatting command. 
    #The resulting string should look something like this:
    #"{cs4\f0\fs24\i "
    opening_formatting_rtf_command = "{" + opening_formatting_rtf_command.split(" ")[0] + " "
    
    return opening_formatting_rtf_command
      
      
#The typeform RTF commands (e.g., r"⠸⠡⠊['⠀']?") will be located using the "re.finditer()" 
#method and will be sliced out to replace them with the character style RTF commands. 
#When assembling the "ocr_string", the text up to the typeform RTF command 
#will be added. The character style RTF command is then inserted, followed 
#by the final portion of the "ocr_string", starting at a number of characters
#corresponding to the length of the typeform RTF command that was sliced out 
#passed its index in the string before modifications. The changes are made 
#in reverse order to prevent indexing issues.
def apply_character_styles_to_i_caps_b_ul_scaps(
    ocr_string, 
    opening_rtf_command,
    closing_rtf_command,
    character_style_index,
    rtf_prolog_text):
    
    opening_rtf_command_matches = re.finditer(opening_rtf_command, ocr_string)
    closing_rtf_command_matches = re.finditer(closing_rtf_command, ocr_string)
    if opening_rtf_command_matches and closing_rtf_command_matches: 

        opening_rtf_command_matches = [match for match in opening_rtf_command_matches]
        closing_rtf_command_matches = [match for match in closing_rtf_command_matches]
    
        opening_rtf_command_match_indices = [match.start() for match in opening_rtf_command_matches]
        closing_rtf_command_match_indices = [match.start() for match in closing_rtf_command_matches]
        
        #We need to remove duplicates (e.g., the opening RTF command would also be found 
        #in the closing RTF command, which contains the numeral zero suffixed to the starting 
        #RTF command. This way, we will be able to make sure that there are as many opening 
        #RTF commands (e.g., r"⠸⠡⠊['⠀']?") as there are closing RTF commands (e.g., r"⠸⠡⠊['⠀']?⠼⠚")
        #so as to avoid introducing mismatched curly braces while substituting the RTF commands for the 
        #curly bracketed character style RTF command.
        opening_rtf_command_match_indices = [index for index in opening_rtf_command_match_indices if index not in closing_rtf_command_match_indices]
        #The closing match lengths will allow the code to skip over the Braille RTF command 
        #when it is slicing it out and replacing it with the character style RTF command.
        closing_match_lengths = [len(match[0]) for match in closing_rtf_command_matches]
        #Only substitute the character style RTF commands for the normal typeform RTF commands 
        #if the number of matches is equal, thus avoiding having mismatched curly braces.
        if (opening_rtf_command_match_indices and closing_rtf_command_match_indices and 
        len(opening_rtf_command_match_indices) == len(closing_rtf_command_match_indices)):
            for i in range(len(closing_rtf_command_match_indices)-1, -1, -1):
                #The closing RTF command is substituted for a closing curly bracket.
                ocr_string = ocr_string[:closing_rtf_command_match_indices[i]] + "}" + ocr_string[closing_rtf_command_match_indices[i]+closing_match_lengths[i]:]
                
            #As changes were made to the "ocr_string", the values of "opening_rtf_command_matches"
            #and "opening_rtf_command_match_indices" both need to be reinitialized.
            opening_rtf_command_matches = re.finditer(opening_rtf_command, ocr_string)
            opening_rtf_command_matches = [match for match in opening_rtf_command_matches]
            #This time there won't be duplicates, as the closing RTF tags (the same as the 
            #opening tags with a zero suffix) have been substituted.
            opening_rtf_command_match_indices = [match.start() for match in opening_rtf_command_matches]
            opening_match_lengths = [len(match[0]) for match in opening_rtf_command_matches]
            #The character style RTF command is extracted from the RTF prolog text string 
            #in the "get_opening_formatting_rtf_command_from_prolog()" function.
            character_style_rtf_command = get_opening_formatting_rtf_command_from_prolog(character_style_index, rtf_prolog_text)
            for i in range(len(opening_rtf_command_match_indices)-1, -1, -1):
                ocr_string = ocr_string[:opening_rtf_command_match_indices[i]] + character_style_rtf_command + ocr_string[opening_rtf_command_match_indices[i]+opening_match_lengths[i]:]

    return ocr_string


#The function "process_braille_typeform_indicators()" will turn the English Braille 
#italics, bold, underline indicators into their respective RTF commands. 
#It will also deal with the capitalization passage and word indicators.
#the capitalization symbol indicators will be dealt with in the  
#"handle_braille_capitalization_symbols()" function.
def process_braille_typeform_indicators(
    ocr_string, 
    ocr_output_file_format, 
    rtf_prolog_text):

    if ocr_output_file_format == "TXT":
        opening_caps_rtf_command = r"\caps "
        closing_caps_rtf_command = r"\caps0 "
        
        opening_italics_rtf_command = r"\i "
        closing_italics_rtf_command = r"\i0 "
        
        opening_bold_rtf_command = r"\b "
        closing_bold_rtf_command = r"\b0 "
        
        opening_underline_rtf_command = r"\ul "
        closing_underline_rtf_command = r"\ul0 "
        
        opening_script_rtf_command = get_opening_formatting_rtf_command_from_prolog(8, rtf_prolog_text)
    
    #Every RTF opening command except the script one 
    #(which always an opening "{" even for TXT files) 
    #will have any "{" characters replaced by an empty 
    #string when dealing with symbol indicators.
    elif ocr_output_file_format == "RTF":
        
        #The function "get_opening_formatting_rtf_command_from_prolog()" will extract 
        #the character style formatting information from the RTF prolog text file
        #for the character style at the index "character_style_index" (e.g., "\cs4")
        #and return them as a string.
        
        #When modifying the character styles ("\csN", where N is the index of the character style) 
        #of the RTF prolog text file "rtf_prolog.txt", it is important to keep them numbered as such:
        #\cs4: Italics Character Style
        #\cs5: Caps Character Style
        #\cs6: Bold Character Style
        #\cs7: Underline Character Style
        #\cs8: Script Braille Formatting Indicator Character Style
        #\cs9: Smallcaps Character Style
        
        #Also, you must avoid including spaces between any formating commands and include a space after your 
        #last formatting command, as in the following example:
        #{\*\cs4\additive\f0\fs{default_body_font_size_half_points}\i \sbasedon3 Italics Character Style;}
        
        #The reason for this is that the code procedurally extracts all of the formatting information 
        #from these styles when applying character style information to the RTF file when processing 
        #English language Braille.
        opening_italics_rtf_command = get_opening_formatting_rtf_command_from_prolog(4, rtf_prolog_text)
        opening_caps_rtf_command = get_opening_formatting_rtf_command_from_prolog(5, rtf_prolog_text)
        opening_bold_rtf_command = get_opening_formatting_rtf_command_from_prolog(6, rtf_prolog_text)
        opening_underline_rtf_command = get_opening_formatting_rtf_command_from_prolog(7, rtf_prolog_text)
        opening_script_rtf_command = get_opening_formatting_rtf_command_from_prolog(8, rtf_prolog_text)
        
        closing_italics_rtf_command = r"}"
        closing_caps_rtf_command = r"}"
        closing_bold_rtf_command = r"}"
        closing_underline_rtf_command = r"}"

    #The following sections deal with text formatting such as capitalization, italics,
    #bold, underline, script, superscript and subscript. These modifications need to be
    #performed after dealing with the contractions and ambiguities, since the code often checks
    #for the presence of letters before a given match, and the formatting inserts closing
    #Rich Text Formatting (RTF) commands that end with zero (such as "\b0"). If a contraction were to
    #be located right after a bold letter, for instance, the previous character
    #would no longer be a letter, but a digit or a space(ex: "⠠ ⠁⠒⠨⠞" or "account", would be converted
    #to "\b ⠁\b0 ⠒⠨⠞" or  \b⠁\b0⠒⠨⠞, depending on whether or not the optional space
    #is inserted after the RTF commands. In any case, the "⠒" character wouldn't have letters on
    #either side and would then be converted to ":".

    #The following section deals with capitalization/uppercase.
    #When the capitalization passage indicator "⠠⠠⠠" is encountered, capitalization
    #continues until the capitalization terminator symbol ("⠠⠄") is met.
    capitalization_passage_matches = re.finditer("⠠⠠⠠", ocr_string)
    capitalization_passage_match_indices = [match.start() for match in capitalization_passage_matches]
    for i in range(len(capitalization_passage_match_indices)-1, -1, -1):
        try:
            index_capitalization_terminator = (ocr_string
            .index("⠠⠄", capitalization_passage_match_indices[i]+3))
            passage_string = (opening_caps_rtf_command +
            ocr_string[capitalization_passage_match_indices[i]+3:index_capitalization_terminator] +
            closing_caps_rtf_command)
            ocr_string = (ocr_string[:capitalization_passage_match_indices[i]] +
            passage_string + ocr_string[index_capitalization_terminator+2:])
        #If the user forgot to put the termination symbols "⠠⠄" to close an capitalization passage
        #or if the OCR misassigned the Braille characters within the termination symbols, these opening
        #capitalization symbols ("⠠⠠⠠") will be changed to an error message to guide the user in
        #proofreading their text.
        except:
            ocr_string = (ocr_string[:capitalization_passage_match_indices[i]] +
            "[Transcription note: a capitalization passage indicator was located here, but no capitalization terminators were found after it.] " +
            ocr_string[capitalization_passage_match_indices[i]+3:])

    #When the capitalization word indicator "⠠⠠" is encountered, capitalization continues
    #until one of the following are met: an empty Braille cell (u"\u2800") or the capitalization
    #termination symbol ("⠠⠄"). As the different formatting terminators (u"\u2800", "⠠⠄") have
    #different lengths, it is important to register the length of the terminator, to skip over
    #the correct amount of characters ("terminator_length") when adding to the updated
    #"ocr_string" what comes after the terminator:
    #("ocr_string[index_capitalization_terminator+terminator_length:]").
    capitalization_word_matches = re.finditer("⠠⠠", ocr_string)
    capitalization_word_match_indices = [match.start() for match in capitalization_word_matches]
    for i in range(len(capitalization_word_match_indices)-1, -1, -1):
        word_starting_index = capitalization_word_match_indices[i]+2
        #The "terminator_found" variable is set to its default value of "False" and will
        #be changed to "True" when a character does not match one found in the
        #"braille_alphabet" list or if the character is either an empty Braille cell (u"\u2800")
        #or the capitalization termination symbol ("⠠⠄"). The index of this character will
        #be stored in the "index_capitalization_terminator" variable and the "for j in..."
        #loop will be broken.
        terminator_found = False
        #If the match is the last one in the "capitalization_word_match_indices" list (the last
        #occurence of the formatting indicator in the document, but the first one processed in the
        #"for" loop):
        if i == len(capitalization_word_match_indices)-1:
            for j in range(capitalization_word_match_indices[i]+2, len(ocr_string)):
                #If the terminator is either a non alphabetic symbol or an empty Braille cell ("u"\u2800""),
                #"terminator_length" is set to 0 in order to include the terminator symbol when updating the
                #"ocr_string".
                if (ocr_string[j] not in (braille_alphabet + contraction_characters) or
                ocr_string[j] == u"\u2800"):
                    index_capitalization_terminator = j
                    terminator_length = 0
                    capitalized_string = (
                    opening_caps_rtf_command +
                     ocr_string[capitalization_word_match_indices[i]+2:index_capitalization_terminator] +
                    closing_caps_rtf_command)
                    ocr_string = (ocr_string[:capitalization_word_match_indices[i]] +
                    capitalized_string + ocr_string[index_capitalization_terminator+terminator_length:])
                    terminator_found = True
                    break
                #If the terminator is the capitalization terminator symbols ("⠠⠄"), "terminator_length" is set to 2
                #in order to skip over the terminator symbols when updating the "ocr_string".
                elif (capitalization_word_match_indices[i] <= len(ocr_string)-3 and
                ocr_string[j:j+2] == "⠠⠄"):
                    index_capitalization_terminator = j
                    terminator_length = 2
                    capitalized_string = (
                    opening_caps_rtf_command +
                    ocr_string[capitalization_word_match_indices[i]+2:index_capitalization_terminator] +
                    closing_caps_rtf_command)
                    ocr_string = (ocr_string[:capitalization_word_match_indices[i]] +
                    capitalized_string + ocr_string[index_capitalization_terminator+terminator_length:])
                    terminator_found = True
                    break
        #If the match isn't the last occurence of the word capitalization indicator, 
        #then the "for" loop below will loop from the character right after the indicator 
        #until the next word capitalization indicator.
        else:
            for k in range(capitalization_word_match_indices[i]+2, capitalization_word_match_indices[i+1]):
                #If the terminator is either a non alphabetic symbol or an empty Braille cell ("u"\u2800""),
                #"terminator_length" is set to 0 in order to include the terminator symbol when updating the
                #"ocr_string".
                if (ocr_string[k] not in (braille_alphabet + contraction_characters) or
                ocr_string[k] == u"\u2800"):
                    index_capitalization_terminator = k
                    terminator_length = 0
                    capitalized_string = (
                    opening_caps_rtf_command +
                    ocr_string[capitalization_word_match_indices[i]+2:index_capitalization_terminator] +
                    closing_caps_rtf_command)
                    ocr_string = (ocr_string[:capitalization_word_match_indices[i]] +
                    capitalized_string + ocr_string[index_capitalization_terminator+terminator_length:])
                    terminator_found = True
                    break
                #If the terminator is the capitalization terminator symbols ("⠠⠄"), "terminator_length" is set to 2
                #in order to skip over the terminator symbols when updating the "ocr_string".
                elif (capitalization_word_match_indices[i] <= len(ocr_string)-3 and
                ocr_string[k:k+2] == "⠠⠄"):
                    index_capitalization_terminator = k
                    terminator_length = 2
                    capitalized_string = (
                    opening_caps_rtf_command +
                    ocr_string[capitalization_word_match_indices[i]+2:index_capitalization_terminator] +
                    closing_caps_rtf_command)
                    ocr_string = (ocr_string[:capitalization_word_match_indices[i]] +
                    capitalized_string + ocr_string[index_capitalization_terminator+terminator_length:])
                    terminator_found = True
                    break

            #In the event that only characters found in the list "braille_alphabet" were
            #encountered in the "for j(or k) in..." loop, then all the characters from the
            #"index ocr_string[capitalization_word_match_indices[i]+1"
            #(following the capitalization symbol) up to the index of the following
            #capitalization symbol must be capitalized. In the case of the first capitalized
            #match analyzed (which is actually the last occurence of the capitalization symbol
            #in the document) the capitalization occurs until the end of the document and
            #"ocr_string[index_capitalization_terminator:]" is not added after
            #the "capitalized_string".
            if terminator_found == False and i == len(capitalization_word_match_indices)-1:
                capitalized_string = (opening_caps_rtf_command +
                ocr_string[capitalization_word_match_indices[i]+2:] +
                closing_caps_rtf_command)
                ocr_string = (ocr_string[:capitalization_word_match_indices[i]] +
                capitalized_string)
            elif terminator_found == False and i != len(capitalization_word_match_indices)-1:
                index_capitalization_terminator = capitalization_word_match_indices[i+1]
                capitalized_string = (opening_caps_rtf_command +
                ocr_string[capitalization_word_match_indices[i]+2:index_capitalization_terminator] +
                closing_caps_rtf_command)
                ocr_string = (ocr_string[:capitalization_word_match_indices[i]] +
                capitalized_string + ocr_string[index_capitalization_terminator:])

    #The following section deals with italics.
    #When the italics passage indicator "⠨⠶" is encountered, italics continues until the
    #italics terminator symbol ("⠨⠄") is met. When assembling the "ocr_string",
    #the text up to the italics match is added, skipping over the two italics passage
    #initiation symbols, the "passage_string" is then inserted, followed by the final
    #portion of the "ocr_string", starting at two characters after the
    #termination symbol (which is two characters in length, hence the
    #ocr_string[index_italics_terminator+2:])
    italics_passage_matches = re.finditer("⠨⠶", ocr_string)
    italics_passage_match_indices = [match.start() for match in italics_passage_matches]
    for i in range(len(italics_passage_match_indices)-1, -1, -1):
        try:
            index_italics_terminator = ocr_string.index("⠨⠄", italics_passage_match_indices[i]+2)
            passage_string = (opening_italics_rtf_command +
            ocr_string[italics_passage_match_indices[i]+2:index_italics_terminator] +
            closing_italics_rtf_command)
            ocr_string = (ocr_string[:italics_passage_match_indices[i]] +
            passage_string + ocr_string[index_italics_terminator+2:])
        #If the user forgot to put the termination symbols "⠨⠄" to close an italics passage
        #or if the OCR misassigned the Braille characters within the termination symbols,
        #these opening italics symbols ("⠨⠶") will be changed to an error message to guide
        #the user in proofreading their text.
        except:
            ocr_string = (ocr_string[:italics_passage_match_indices[i]] +
            "[Transcription note: an italics passage indicator was located here, but no italics terminators were found after it.] " +
            ocr_string[italics_passage_match_indices[i]+2:])


    #When the italics word indicator "⠨⠂" is encountered, italics continues until
    #one of the following are met: an empty Braille cell (u"\u2800") or the italics
    #termination symbol ("⠨⠄"). As the different formatting terminators (u"\u2800", "⠨⠄")
    #have different lengths, it is important to register the length of the terminator,
    #to skip over the correct amount of characters ("terminator_length") when adding to
    #the updated "ocr_string" what comes after the terminator
    #("ocr_string[index_italics_terminator+terminator_length:]").
    italics_word_matches = re.finditer("⠨⠂", ocr_string)
    italics_word_match_indices = [match.start() for match in italics_word_matches]
    for i in range(len(italics_word_match_indices)-1, -1, -1):
        #The "terminator_found" variable is set to its default value of "False" and will
        #be changed to "True" when a character is either an empty Braille cell (u"\u2800")
        #or the italics termination symbol ("⠨⠄"). The index of this character will be
        #stored in the "index_italics_terminator" variable and the "for j in..." loop will be broken.
        terminator_found = False
        #If the match is the last one in the "italics_word_match_indices" list (the last
        #occurrence of the formatting indicator in the document, but the first one processed in the
        #"for" loop):
        if i == len(italics_word_match_indices)-1:
            for j in range(italics_word_match_indices[i]+2, len(ocr_string)):
                if ocr_string[j] == u"\u2800":
                    index_italics_terminator = j
                    terminator_length = 0
                    italicized_string = (
                    opening_italics_rtf_command +
                    ocr_string[italics_word_match_indices[i]+2:index_italics_terminator] +
                    closing_italics_rtf_command)
                    ocr_string = (ocr_string[:italics_word_match_indices[i]] +
                    italicized_string + ocr_string[index_italics_terminator+terminator_length:])
                    terminator_found = True
                    break

                elif (italics_word_match_indices[i] <= len(ocr_string)-3 and
                ocr_string[j:j+2] == "⠨⠄"):
                    index_italics_terminator = j
                    terminator_length = 2
                    italicized_string = (
                    opening_italics_rtf_command +
                    ocr_string[italics_word_match_indices[i]+2:index_italics_terminator] +
                    closing_italics_rtf_command)
                    ocr_string = (ocr_string[:italics_word_match_indices[i]] +
                    italicized_string + ocr_string[index_italics_terminator+terminator_length:])
                    terminator_found = True
                    break
        #If the match isn't the last occurence of the word italics indicator, 
        #then the "for" loop below will loop from the character right after the indicator 
        #until the next word italics indicator.
        else:
            for k in range(italics_word_match_indices[i]+2, italics_word_match_indices[i+1]):
                if ocr_string[k] == u"\u2800":
                    index_italics_terminator = k
                    terminator_length = 0
                    italicized_string = (
                    opening_italics_rtf_command +
                    ocr_string[italics_word_match_indices[i]+2:index_italics_terminator] +
                    closing_italics_rtf_command)
                    ocr_string = (ocr_string[:italics_word_match_indices[i]] +
                    italicized_string + ocr_string[index_italics_terminator+terminator_length:])
                    terminator_found = True
                    break
                elif (italics_word_match_indices[i] <= len(ocr_string)-3 and
                ocr_string[k:k+2] == "⠨⠄"):
                    index_italics_terminator = k
                    terminator_length = 2
                    italicized_string = (
                    opening_italics_rtf_command +
                    ocr_string[italics_word_match_indices[i]+2:index_italics_terminator] +
                    closing_italics_rtf_command)
                    ocr_string = (ocr_string[:italics_word_match_indices[i]] +
                    italicized_string + ocr_string[index_italics_terminator+terminator_length:])
                    terminator_found = True
                    break
        #In the event that no empty Braille cells (u"\u2800") nor italics termination symbols ("⠨⠄")
        #were encountered in the "for j (or k) in..." loop, then all the characters from the index
        #"ocr_string[italics_word_match_indices[i]+2" (following the italics symbol) up to
        #the index of the following italics symbol must be italicized.
        #In the case of the first italicized match analyzed (which is actually the last occurence
        #of the italics symbol in the document) the italics occurs until the end of the document and
        #"ocr_string[index_italics_terminator:]" is not added after the "italicized_string".
        if terminator_found == False and i == len(italics_word_match_indices)-1:
            index_italics_terminator = len(ocr_string)-1
            italicized_string = opening_italics_rtf_command + ocr_string[italics_word_match_indices[i]+2:] + closing_italics_rtf_command
            ocr_string = (ocr_string[:italics_word_match_indices[i]] +
            italicized_string)
        elif terminator_found == False and i != len(italics_word_match_indices)-1:
            index_italics_terminator = italics_word_match_indices[i+1]
            italicized_string = (opening_italics_rtf_command +
            ocr_string[italics_word_match_indices[i]+2:index_italics_terminator] + closing_italics_rtf_command)
            ocr_string = (ocr_string[:italics_word_match_indices[i]] +
            italicized_string + ocr_string[index_italics_terminator:])

    #When the italics symbol indicator "⠨⠆" is encountered, italics is applied only to the following letter.
    italics_symbol_matches = re.finditer("⠨⠆", ocr_string)
    italics_symbol_match_indices = [match.start() for match in italics_symbol_matches]

    for i in range(len(italics_symbol_match_indices)-1, -1, -1):
        #Every RTF opening command except the script one 
        #(which always an opening "{" even for TXT files) 
        #will have any "{" characters replaced by an empty 
        #string when dealing with symbol indicators.
        letter_after_italics_symbol = r"{" + opening_italics_rtf_command.replace("{", "") + ocr_string[italics_symbol_match_indices[i]+2] + "}"
        #If the "⠨⠆" match occurs before the last character in the document, that character is italicized
        #and added to the substring of "ocr_string" up to (but not including) the "⠨⠆".
        if italics_symbol_match_indices[i] == 0 and len(ocr_string) >= 4:
            ocr_string = (letter_after_italics_symbol +
            ocr_string[italics_symbol_match_indices[i]+3:])
        elif italics_symbol_match_indices[i] == len(ocr_string)-3:
            ocr_string = (ocr_string[:italics_symbol_match_indices[i]]
             + letter_after_italics_symbol)
        #If the "⠨⠆" match is located before the last character in the document, the rest of the
        #"ocr_string" after the italicized letter (3 indices away from the "⠨⠆" match)
        #will be added to the updated "ocr_string", after the italicized letter.
        elif italics_symbol_match_indices[i] < len(ocr_string)-3:
            ocr_string = (ocr_string[:italics_symbol_match_indices[i]]
            + letter_after_italics_symbol + ocr_string[italics_symbol_match_indices[i] + 3:])

    #The following section deals with bold.
    #When the bold passage indicator "⠘⠶" is encountered, bold continues until the
    #bold terminator symbol ("⠘⠄") is met. When assembling the "ocr_string",
    #the text up to the bold match is added, skipping over the two bold passage
    #initiation symbols, the "passage_string" is then inserted, followed by the final
    #portion of the "ocr_string", starting at two characters after the
    #termination symbol (which is two characters in length, hence the
    #ocr_string[index_bold_terminator+2:])
    bold_passage_matches = re.finditer("⠘⠶", ocr_string)
    bold_passage_match_indices = [match.start() for match in bold_passage_matches]
    for i in range(len(bold_passage_match_indices)-1, -1, -1):
        try:
            index_bold_terminator = ocr_string.index("⠘⠄", bold_passage_match_indices[i]+2)
            passage_string = (opening_bold_rtf_command +
            ocr_string[bold_passage_match_indices[i]+2:index_bold_terminator] + closing_bold_rtf_command)
            ocr_string = (ocr_string[:bold_passage_match_indices[i]] +
            passage_string + ocr_string[index_bold_terminator+2:])
        #If the user forgot to put the termination symbols "⠘⠄" to close an bold passage or
        #if the OCR misassigned the Braille characters within the termination symbols, these
        #opening bold symbols ("⠘⠶") will be changed to an error message to guide the user in
        #proofreading their text.
        except:
            ocr_string = (ocr_string[:bold_passage_match_indices[i]] +
            "[Transcription note: a bold passage indicator was located here, but no bold terminators were found after it.] " +
            ocr_string[bold_passage_match_indices[i]+2:])


    #When the bold word indicator "⠘⠂" is encountered, bold continues until one of the
    #following are met: an empty Braille cell (u"\u2800") or the bold termination symbol ("⠘⠄").
    #As the different formatting terminators (u"\u2800", "⠘⠄") have different lengths, it is important
    #to register the length of the terminator, to skip over the correct amount of characters
    #("terminator_length") when adding to the updated "ocr_string" what comes after
    #the terminator ("ocr_string[index_bold_terminator+terminator_length:]").
    bold_word_matches = re.finditer("⠘⠂", ocr_string)
    bold_word_match_indices = [match.start() for match in bold_word_matches]
    for i in range(len(bold_word_match_indices)-1, -1, -1):
        #The "terminator_found" variable is set to its default value of "False" and will
        #be changed to "True" when a character is either an empty Braille cell (u"\u2800")
        #or the bold termination symbol ("⠘⠄"). The index of this character will be
        #stored in the "index_bold_terminator" variable and the "for j in..." loop will be broken.
        terminator_found = False
        #If the match is the last one in the "bold_word_match_indices" list (the last
        #occurrence of the formatting indicator in the document, but the first one processed in the
        #"for" loop):
        if i == len(bold_word_match_indices)-1:
            for j in range(bold_word_match_indices[i]+2, len(ocr_string)):
                if ocr_string[j] == u"\u2800":
                    index_bold_terminator = j
                    terminator_length = 0
                    bold_string = (
                    opening_bold_rtf_command +
                    ocr_string[bold_word_match_indices[i]+2:index_bold_terminator] +
                    closing_bold_rtf_command)
                    ocr_string = (ocr_string[:bold_word_match_indices[i]] +
                    bold_string + ocr_string[index_bold_terminator+terminator_length:])
                    terminator_found = True
                    break
                elif (bold_word_match_indices[i] <= len(ocr_string)-3 and
                ocr_string[j:j+2] == "⠘⠄"):
                    index_bold_terminator = j
                    terminator_length = 2
                    bold_string = (
                    opening_bold_rtf_command +
                    ocr_string[bold_word_match_indices[i]+2:index_bold_terminator] +
                    closing_bold_rtf_command)
                    ocr_string = (ocr_string[:bold_word_match_indices[i]] +
                    bold_string + ocr_string[index_bold_terminator+terminator_length:])
                    terminator_found = True
                    break
        #If the match isn't the last occurence of the word bold indicator, 
        #then the "for" loop below will loop from the character right after the indicator 
        #until the next word bold indicator.
        else:
            for k in range(bold_word_match_indices[i]+2, bold_word_match_indices[i+1]):
                if ocr_string[k] == u"\u2800":
                    index_bold_terminator = k
                    terminator_length = 0
                    bold_string = (
                    opening_bold_rtf_command +
                    ocr_string[bold_word_match_indices[i]+2:index_bold_terminator] + closing_bold_rtf_command)
                    ocr_string = (ocr_string[:bold_word_match_indices[i]] +
                    bold_string + ocr_string[index_bold_terminator+terminator_length:])
                    terminator_found = True
                    break
                elif (bold_word_match_indices[i] <= len(ocr_string)-3 and
                ocr_string[k:k+2] == "⠘⠄"):
                    index_bold_terminator = k
                    terminator_length = 2
                    bold_string = (
                    opening_bold_rtf_command +
                    ocr_string[bold_word_match_indices[i]+2:index_bold_terminator] + closing_bold_rtf_command)
                    ocr_string = (ocr_string[:bold_word_match_indices[i]] +
                    bold_string + ocr_string[index_bold_terminator+terminator_length:])
                    terminator_found = True
                    break
        #In the event that no empty Braille cells (u"\u2800") nor bold termination symbols ("⠘⠄")
        #were encountered in the "for j (or k) in..." loop, then all the characters from the index
        #"ocr_string[bold_word_match_indices[i]+2" (following the bold symbol) up to
        #the index of the following bold symbol must be in bold format.
        #In the case of the first bold match analyzed (which is actually the last occurence
        #of the bold symbol in the document) the bold occurs until the end of the document and
        #"ocr_string[index_bold_terminator:]" is not added after the "bold_string".
        if terminator_found == False and i == len(bold_word_match_indices)-1:
            index_bold_terminator = len(ocr_string)-1
            bold_string = opening_bold_rtf_command + ocr_string[bold_word_match_indices[i]+2:] + closing_bold_rtf_command
            ocr_string = (ocr_string[:bold_word_match_indices[i]] +
            bold_string)
        elif terminator_found == False and i != len(bold_word_match_indices)-1:
            index_bold_terminator = bold_word_match_indices[i+1]
            bold_string = (opening_bold_rtf_command +
            ocr_string[bold_word_match_indices[i]+2:index_bold_terminator] + closing_bold_rtf_command)
            ocr_string = (ocr_string[:bold_word_match_indices[i]] +
            bold_string + ocr_string[index_bold_terminator:])

    #When the bold symbol indicator "⠘⠆" is encountered, bold is applied only to the following letter.
    bold_symbol_matches = re.finditer("⠘⠆", ocr_string)
    bold_symbol_match_indices = [match.start() for match in bold_symbol_matches]

    for i in range(len(bold_symbol_match_indices)-1, -1, -1):
        #Every RTF opening command except the script one 
        #(which always an opening "{" even for TXT files) 
        #will have any "{" characters replaced by an empty 
        #string when dealing with symbol indicators.
        letter_after_bold_symbol = r"{" + opening_bold_rtf_command.replace("{", "") + ocr_string[bold_symbol_match_indices[i]+2] + "}"
        #If the "⠘⠆" match occurs before the last character in the document, that character is
        #converted to bold format and added to the substring of "ocr_string" up to
        #(but not including) the "⠘⠆".
        if bold_symbol_match_indices[i] == 0 and len(ocr_string) >= 4:
            ocr_string = (letter_after_bold_symbol +
            ocr_string[bold_symbol_match_indices[i]+3:])
        elif bold_symbol_match_indices[i] == len(ocr_string)-3:
            ocr_string = (ocr_string[:bold_symbol_match_indices[i]]
             + letter_after_bold_symbol)
        #If the "⠘⠆" match is located before the last character in the document, the rest of the
        #"ocr_string" after the bold letter (3 indices away from the "⠘⠆" match)
        #will be added to the updated "ocr_string", after the bold letter.
        elif bold_symbol_match_indices[i] < len(ocr_string)-3:
            ocr_string = (ocr_string[:bold_symbol_match_indices[i]]
            + letter_after_bold_symbol + ocr_string[bold_symbol_match_indices[i] + 3:])


    #The following section deals with underline.
    #When the underline passage indicator "⠸⠶" is encountered, underline continues until the
    #underline terminator symbol ("⠸⠄") is met. When assembling the "ocr_string",
    #the text up to the underline match is added, skipping over the two underline passage
    #initiation symbols, the "passage_string" is then inserted, followed by the final
    #portion of the "ocr_string", starting at two characters after the
    #termination symbol (which is two characters in length, hence the
    #ocr_string[index_underline_terminator+2:])
    underline_passage_matches = re.finditer("⠸⠶", ocr_string)
    underline_passage_match_indices = [match.start() for match in underline_passage_matches]
    for i in range(len(underline_passage_match_indices)-1, -1, -1):
        try:
            index_underline_terminator = ocr_string.index("⠸⠄", underline_passage_match_indices[i]+2)
            passage_string = (opening_underline_rtf_command +
            ocr_string[underline_passage_match_indices[i]+2:index_underline_terminator] + closing_underline_rtf_command)
            ocr_string = (ocr_string[:underline_passage_match_indices[i]] +
            passage_string + ocr_string[index_underline_terminator+2:])
        #If the user forgot to put the termination symbols "⠸⠄" to close an underline passage
        #or if the OCR misassigned the Braille characters within the termination symbols,
        #these opening underline symbols ("⠸⠶") will be changed to an error message to guide
        #the user in proofreading their text.
        except:
            ocr_string = (ocr_string[:underline_passage_match_indices[i]] +
            "[Transcription note: An underline passage indicator was located here, but no underline terminators were found after it.] " +
            ocr_string[underline_passage_match_indices[i]+2:])


    #When the underline word indicator "⠸⠂" is encountered, underline continues until one
    #of the following are met: an empty Braille cell (u"\u2800") or the underline termination
    #symbol ("⠸⠄"). As the different formatting terminators (u"\u2800", "⠸⠄") have different
    #lengths, it is important to register the length of the terminator, to skip over the correct
    #amount of characters ("terminator_length") when adding to the updated "ocr_string"
    #what comes after the terminator ("ocr_string[index_underline_terminator+terminator_length:]").
    underline_word_matches = re.finditer("⠸⠂", ocr_string)
    underline_word_match_indices = [match.start() for match in underline_word_matches]
    for i in range(len(underline_word_match_indices)-1, -1, -1):
        #The "terminator_found" variable is set to its default value of "False" and will
        #be changed to "True" when a character is either an empty Braille cell (u"\u2800")
        #or the underline termination symbol ("⠸⠄"). The index of this character will be
        #stored in the "index_underline_terminator" variable and the "for j in..." loop will be broken.
        terminator_found = False
        #If the match is the last one in the "underline_word_match_indices" list (the last
        #occurrence of the formatting indicator in the document, but the first one processed in the
        #"for" loop):
        if i == len(underline_word_match_indices)-1:
            for j in range(underline_word_match_indices[i]+2, len(ocr_string)):
                if ocr_string[j] == u"\u2800":
                    index_underline_terminator = j
                    terminator_length = 0
                    underline_string = (
                    opening_underline_rtf_command +
                    ocr_string[underline_word_match_indices[i]+2:index_underline_terminator] +
                    closing_underline_rtf_command)
                    ocr_string = (ocr_string[:underline_word_match_indices[i]] +
                    underline_string + ocr_string[index_underline_terminator+terminator_length:])
                    terminator_found = True
                    break
                elif (underline_word_match_indices[i] <= len(ocr_string)-3 and
                ocr_string[j:j+2] == "⠸⠄"):
                    index_underline_terminator = j
                    terminator_length = 2
                    underline_string = (
                    opening_underline_rtf_command +
                    ocr_string[underline_word_match_indices[i]+2:index_underline_terminator] +
                    closing_underline_rtf_command)
                    ocr_string = (ocr_string[:underline_word_match_indices[i]] +
                    underline_string + ocr_string[index_underline_terminator+terminator_length:])
                    terminator_found = True
                    break
        #If the match isn't the last occurence of the underline capitalization indicator, 
        #then the "for" loop below will loop from the character right after the indicator 
        #until the next underline capitalization indicator.
        else:
            for k in range(underline_word_match_indices[i]+2, underline_word_match_indices[i+1]):
                if ocr_string[k] == u"\u2800":
                    index_underline_terminator = k
                    terminator_length = 0
                    underline_string = (
                    opening_underline_rtf_command +
                    ocr_string[underline_word_match_indices[i]+2:index_underline_terminator] +
                    closing_underline_rtf_command)
                    ocr_string = (ocr_string[:underline_word_match_indices[i]] +
                    underline_string + ocr_string[index_underline_terminator+terminator_length:])
                    terminator_found = True
                    break
                elif (underline_word_match_indices[i] <= len(ocr_string)-3 and
                ocr_string[k:k+2] == "⠸⠄"):
                    index_underline_terminator = k
                    terminator_length = 2
                    underline_string = (
                    opening_underline_rtf_command +
                    ocr_string[underline_word_match_indices[i]+2:index_underline_terminator] +
                    closing_underline_rtf_command)
                    ocr_string = (ocr_string[:underline_word_match_indices[i]] +
                    underline_string + ocr_string[index_underline_terminator+terminator_length:])
                    terminator_found = True
                    break
        #In the event that no empty Braille cells (u"\u2800") nor underline termination symbols ("⠸⠄")
        #were encountered in the "for j (or k) in..." loop, then all the characters from the index
        #"ocr_string[underline_word_match_indices[i]+2" (following the underline symbol) up to
        #the index of the following underline symbol must be underlined.
        #In the case of the first underline match analyzed (which is actually the last occurence
        #of the underline symbol in the document) the underline occurs until the end of the document and
        #"ocr_string[index_underline_terminator:]" is not added after the "underline_string".
        if terminator_found == False and i == len(underline_word_match_indices)-1:
            index_underline_terminator = len(ocr_string)-1
            underline_string = opening_underline_rtf_command + ocr_string[underline_word_match_indices[i]+2:] + closing_underline_rtf_command
            ocr_string = (ocr_string[:underline_word_match_indices[i]] +
            underline_string)
        elif terminator_found == False and i != len(underline_word_match_indices)-1:
            index_underline_terminator = underline_word_match_indices[i+1]
            underline_string = (opening_underline_rtf_command +
            ocr_string[underline_word_match_indices[i]+2:index_underline_terminator] + closing_underline_rtf_command)
            ocr_string = (ocr_string[:underline_word_match_indices[i]] +
            underline_string + ocr_string[index_underline_terminator:])

    #When the underline symbol indicator "⠸⠆" is encountered, underline is applied only to the following letter.
    underline_symbol_matches = re.finditer("⠸⠆", ocr_string)
    underline_symbol_match_indices = [match.start() for match in underline_symbol_matches]

    for i in range(len(underline_symbol_match_indices)-1, -1, -1):
        #Every RTF opening command except the script one 
        #(which always an opening "{" even for TXT files) 
        #will have any "{" characters replaced by an empty 
        #string when dealing with symbol indicators.
        letter_after_underline_symbol = r"{" + opening_underline_rtf_command.replace("{", "") + ocr_string[underline_symbol_match_indices[i]+2] + "}"
        #If the "⠸⠆" match occurs before the last character in the document, that character is underlined and added
        #to the substring of "ocr_string" up to (but not including) the "⠸⠆".
        if underline_symbol_match_indices[i] == 0 and len(ocr_string) >= 4:
            ocr_string = (letter_after_underline_symbol +
            ocr_string[underline_symbol_match_indices[i]+3:])
        elif underline_symbol_match_indices[i] == len(ocr_string)-3:
            ocr_string = (ocr_string[:underline_symbol_match_indices[i]]
             + letter_after_underline_symbol)
        #If the "⠸⠆" match is located before the last character in the document, the rest of the
        #"ocr_string" after the underline letter (3 indices away from the "⠸⠆" match)
        #will be added to the updated "ocr_string", after the underline letter.
        elif underline_symbol_match_indices[i] < len(ocr_string)-3:
            ocr_string = (ocr_string[:underline_symbol_match_indices[i]]
            + letter_after_underline_symbol + ocr_string[underline_symbol_match_indices[i] + 3:])


    #The following section deals with script (which maps to the rtf command "\fs56" that
    #increases the font size to 56 points. This could be useful for titles and the user
    #could customize the default font settings associated with the script typeform).
    #When the script passage indicator "⠈⠶" is encountered, script continues until the
    #script terminator symbol ("⠈⠄") is met. When assembling the "ocr_string",
    #the text up to the script match is added, skipping over the two script passage
    #initiation symbols, the "passage_string" is then inserted, followed by the final
    #portion of the "ocr_string", starting at two characters after the
    #termination symbol (which is two characters in length, hence the
    #ocr_string[index_script_terminator+2:])
    script_passage_matches = re.finditer("⠈⠶", ocr_string)
    script_passage_match_indices = [match.start() for match in script_passage_matches]
    for i in range(len(script_passage_match_indices)-1, -1, -1):
        try:
            index_script_terminator = ocr_string.index("⠈⠄", script_passage_match_indices[i]+2)
            passage_string = (opening_script_rtf_command +
            ocr_string[script_passage_match_indices[i]+2:index_script_terminator] + "}")
            ocr_string = (ocr_string[:script_passage_match_indices[i]] +
            passage_string + ocr_string[index_script_terminator+2:])
        #If the user forgot to put the termination symbols "⠈⠄" to close an script passage
        #or if the OCR misassigned the Braille characters within the termination symbols,
        #these opening script symbols ("⠈⠶") will be changed to an error message to guide
        #the user in proofreading their text.
        except:
            ocr_string = (ocr_string[:script_passage_match_indices[i]] +
            "[Transcription note: a script passage indicator was located here, but no script terminators were found after it.] " +
            ocr_string[script_passage_match_indices[i]+2:])

    #When the script word indicator "⠈⠂" is encountered, script continues until one of
    #the following are met: an empty Braille cell (u"\u2800") or the script termination
    #symbol ("⠈⠄"). As the different formatting terminators (u"\u2800", "⠈⠄") have different
    #lengths, it is important to register the length of the terminator, to skip over the
    #correct amount of characters ("terminator_length") when adding to the updated
    #"ocr_string" what comes after the terminator
    #("ocr_string[index_script_terminator+terminator_length:]").
    script_word_matches = re.finditer("⠈⠂", ocr_string)
    script_word_match_indices = [match.start() for match in script_word_matches]
    for i in range(len(script_word_match_indices)-1, -1, -1):
        #The "terminator_found" variable is set to its default value of "False" and will
        #be changed to "True" when a character is either an empty Braille cell (u"\u2800")
        #or the script termination symbol ("⠈⠄"). The index of this character will be
        #stored in the "index_script_terminator" variable and the "for j in..." loop will be broken.
        terminator_found = False
        #If the match is the last one in the "script_word_match_indices" list (the last
        #occurrence of the formatting indicator in the document, but the first one processed in the
        #"for" loop):
        if i == len(script_word_match_indices)-1:
            for j in range(script_word_match_indices[i]+2, len(ocr_string)):
                if ocr_string[j] == u"\u2800":
                    index_script_terminator = j
                    terminator_length = 0
                    script_string = (
                    opening_script_rtf_command +
                    ocr_string[script_word_match_indices[i]+2:index_script_terminator] + "}")
                    ocr_string = (ocr_string[:script_word_match_indices[i]] +
                    script_string + ocr_string[index_script_terminator+terminator_length:])
                    terminator_found = True
                    break
                elif (script_word_match_indices[i] <= len(ocr_string)-3 and
                ocr_string[j:j+2] == "⠈⠄"):
                    index_script_terminator = j
                    terminator_length = 2
                    script_string = (
                    opening_script_rtf_command +
                    ocr_string[script_word_match_indices[i]+2:index_script_terminator] + "}")
                    ocr_string = (ocr_string[:script_word_match_indices[i]] +
                    script_string + ocr_string[index_script_terminator+terminator_length:])
                    terminator_found = True
                    break
        #If the match isn't the last occurence of the word script indicator, 
        #then the "for" loop below will loop from the character right after the indicator 
        #until the next word script indicator.
        else:
            for k in range(script_word_match_indices[i]+2, script_word_match_indices[i+1]):
                if ocr_string[k] == u"\u2800":
                    index_script_terminator = k
                    terminator_length = 0
                    script_string = (
                    opening_script_rtf_command +
                    ocr_string[script_word_match_indices[i]+2:index_script_terminator] + "}")
                    ocr_string = (ocr_string[:script_word_match_indices[i]] +
                    script_string + ocr_string[index_script_terminator+terminator_length:])
                    terminator_found = True
                    break
                elif (script_word_match_indices[i] <= len(ocr_string)-3 and
                ocr_string[k:k+2] == "⠈⠄"):
                    index_script_terminator = k
                    terminator_length = 2
                    script_string = (
                    opening_script_rtf_command +
                    ocr_string[script_word_match_indices[i]+2:index_script_terminator] + "}")
                    ocr_string = (ocr_string[:script_word_match_indices[i]] +
                    script_string + ocr_string[index_script_terminator+terminator_length:])
                    terminator_found = True
                    break
        #In the event that no empty Braille cells (u"\u2800") nor script termination symbols ("⠈⠄")
        #were encountered in the "for j (or k) in..." loop, then all the characters from the index
        #"ocr_string[script_word_match_indices[i]+2" (following the script symbol) up to
        #the index of the following script symbol must be in script format.
        #In the case of the first script match analyzed (which is actually the last occurence
        #of the script symbol in the document) the script occurs until the end of the document and
        #"ocr_string[index_script_terminator:]" is not added after the "script_string".
        if terminator_found == False and i == len(script_word_match_indices)-1:
            index_script_terminator = len(ocr_string)-1
            script_string = opening_script_rtf_command + ocr_string[script_word_match_indices[i]+2:] + "}"
            ocr_string = (ocr_string[:script_word_match_indices[i]] +
            script_string)
        elif terminator_found == False and i != len(script_word_match_indices)-1:
            index_script_terminator = script_word_match_indices[i+1]
            script_string = (opening_script_rtf_command +
            ocr_string[script_word_match_indices[i]+2:index_script_terminator] + "}")
            ocr_string = (ocr_string[:script_word_match_indices[i]] +
            script_string + ocr_string[index_script_terminator:])

    #When the script symbol indicator "⠈⠆" is encountered, script is applied only to the following letter.
    script_symbol_matches = re.finditer("⠈⠆", ocr_string)
    script_symbol_match_indices = [match.start() for match in script_symbol_matches]

    for i in range(len(script_symbol_match_indices)-1, -1, -1):
        letter_after_script_symbol = opening_script_rtf_command + ocr_string[script_symbol_match_indices[i]+2] + "}"
        #If the "⠈⠆" match occurs before the last character in the document, that character is converted
        #to script format and added to the substring of "ocr_string" up to (but not including) the "⠈⠆".
        if script_symbol_match_indices[i] == 0 and len(ocr_string) >= 4:
            ocr_string = letter_after_script_symbol + ocr_string[script_symbol_match_indices[i]+3:]
        elif script_symbol_match_indices[i] == len(ocr_string)-3:
            ocr_string = (ocr_string[:script_symbol_match_indices[i]]
             + letter_after_script_symbol)
        #If the "⠈⠆" match is located before the last character in the document, the rest of the
        #"ocr_string" after the script letter (3 indices away from the "⠈⠆" match)
        #will be added to the updated "ocr_string", after the script letter.
        elif script_symbol_match_indices[i] < len(ocr_string)-3:
            ocr_string = (ocr_string[:script_symbol_match_indices[i]]
            + letter_after_script_symbol + ocr_string[script_symbol_match_indices[i] + 3:])

    return ocr_string

#The "deal_with_numeric_indicators()" function will transcribe 
#the digits following a numeric mode indicator ("⠼").
def deal_with_numeric_indicators(
    decimal_point_braille_character_list,
    numeric_fraction_line_braille_character_list,
    ocr_string,
    current_braille_mode,
    thousandths_separator_braille_character_list = None):
    #If in coding mode, we do not want thousandths separators, as otherwise 
    #something like "⠼⠉⠂⠊⠝⠊⠝⠊⠝" would read "2,9ninin" instead of "2,ininin".
    if current_braille_mode == coding_braille_mode_string:
        
        #The following section deals with numerals, which are transcribed on a one-to-one basis
        #based on their a-j Braille equivalents. This section, along with the grade I section
        #above, needs to be carried out before doing any other changes to the document, to avoid mixups.
        numeral_characters = {
            "⠁":"1", "⠃":"2", "⠉":"3", "⠙":"4", "⠑":"5",
            "⠋":"6", "⠛":"7", "⠓":"8", "⠊":"9", "⠚":"0",
            decimal_point_braille_character_list[0]: decimal_point_braille_character_list[1], 
            numeric_fraction_line_braille_character_list[0]:numeric_fraction_line_braille_character_list[1]
        }
        #When the numeric indicator "⠼" is encountered, transcription of the numerals continue as long as
        #the following characters are encountered: the Braille characters for letters "a" to "j",
        #commas "⠂", periods "⠲" (or decimal points or computer dots) and fraction lines "⡈".
        mapping_table_numerals = ocr_string.maketrans(numeral_characters)
        numeric_symbol_matches = re.finditer("⠼", ocr_string)
        numeric_symbol_match_indices = [match.start() for match in numeric_symbol_matches]
    
        list_of_numeral_characters = ["⠁", "⠃", "⠉", "⠙", "⠑", "⠋", "⠛", "⠓", "⠊", "⠚", 
            decimal_point_braille_character_list[0], numeric_fraction_line_braille_character_list[0]]
    else:
        #The following section deals with numerals, which are transcribed on a one-to-one basis
        #based on their a-j Braille equivalents. This section, along with the grade I section
        #above, needs to be carried out before doing any other changes to the document, to avoid mixups.
        numeral_characters = {
            "⠁":"1", "⠃":"2", "⠉":"3", "⠙":"4", "⠑":"5",
            "⠋":"6", "⠛":"7", "⠓":"8", "⠊":"9", "⠚":"0",
            decimal_point_braille_character_list[0]: decimal_point_braille_character_list[1], 
            numeric_fraction_line_braille_character_list[0]:numeric_fraction_line_braille_character_list[1],
            thousandths_separator_braille_character_list[0]:thousandths_separator_braille_character_list[1]
        }
        #When the numeric indicator "⠼" is encountered, transcription of the numerals continue as long as
        #the following characters are encountered: the Braille characters for letters "a" to "j",
        #commas "⠂", periods "⠲" (or decimal points or computer dots) and fraction lines "⡈".
        mapping_table_numerals = ocr_string.maketrans(numeral_characters)
        numeric_symbol_matches = re.finditer("⠼", ocr_string)
        numeric_symbol_match_indices = [match.start() for match in numeric_symbol_matches]
        
        list_of_numeral_characters = ["⠁", "⠃", "⠉", "⠙", "⠑", "⠋", "⠛", "⠓", "⠊", "⠚", 
            decimal_point_braille_character_list[0], numeric_fraction_line_braille_character_list[0], 
            thousandths_separator_braille_character_list[0]]
    #Looping through the "numeric_symbol_match_indices" list in reverse order, as some numeric symbols "⠼"
    #will be removed as the Braille digits are converted to the printed numbers. This way, we avoid staggering
    #the indices.
    for i in range(len(numeric_symbol_match_indices)-1, -1, -1):
        #The "terminator_found" variable is set to its default value of "False" and will
        #be changed to "True" when a character does not match one found in the "list_of_numeral_characters".
        #The index of this character will be stored in the "index_numeral_terminator" variable and the "for j in..."
        #loop will be broken. Since the character at the "index_numeral_terminator" is relevant and needs to
        #be maintained in the updated "ocr_string", nothing is added to it when adding the
        #remainder of the string after the hit ("ocr_string[index_numeral_terminator:]"), as
        #opposed to some grade I examples above which had superfluous Braille terminator characters "⠰⠄"
        #that needed to be skipped over by adding +2 to the index of the terminator.
        terminator_found = False
        #The first numeric symbol match screened is actually the last one found in the document
        #(to prevent staggering indices when removing the numeric indicator symbols "⠼"),
        #when i equals the last index in the list "numeric_symbol_match_indices".
        if i == len(numeric_symbol_match_indices)-1:
            for j in range(numeric_symbol_match_indices[i]+1, len(ocr_string)):
                if ocr_string[j] not in list_of_numeral_characters:
                    index_numeral_terminator = j
                    numeral_string = (
                    ocr_string[numeric_symbol_match_indices[i]+1:index_numeral_terminator]
                    .translate(mapping_table_numerals))
                    ocr_string = (ocr_string[:numeric_symbol_match_indices[i]] +
                    numeral_string + ocr_string[index_numeral_terminator:])
                    terminator_found = True
                    break
        #If the match isn't the last occurence of the numeric symbol indicator, 
        #then the "for" loop below will loop from the character right after the indicator 
        #until the next numeric symbol indicator.
        else:
            for k in range(numeric_symbol_match_indices[i]+1, numeric_symbol_match_indices[i+1]):
                if ocr_string[k] not in list_of_numeral_characters:
                    index_numeral_terminator = k
                    numeral_string = (
                    ocr_string[numeric_symbol_match_indices[i]+1:index_numeral_terminator]
                    .translate(mapping_table_numerals))
                    ocr_string = (ocr_string[:numeric_symbol_match_indices[i]] +
                    numeral_string + ocr_string[index_numeral_terminator:])
                    terminator_found = True
                    break

        #In the event that only characters found in the list "list_of_numeral_characters" were
        #encountered in the "for j (or k) in..." loop, then all the characters from the index
        #ocr_string[numeric_symbol_match_indices[i]+1 (following the numeric symbol)
        #up to the index of the following numeric symbol will be converted to numbers. In the
        #case of the first numeric match analyzed (which is actually the last occurence of
        #the numeric symbol in the document) the transcription to numbers occurs until the
        #end of the document and "ocr_string[index_numeral_terminator:]" is not
        #added after the "numeral_string".
        if terminator_found == False and i == len(numeric_symbol_match_indices)-1:
            numeral_string = (ocr_string[numeric_symbol_match_indices[i]+1:]
            .translate(mapping_table_numerals))
            ocr_string = (ocr_string[:numeric_symbol_match_indices[i]] +
            numeral_string)
        elif terminator_found == False and i != len(numeric_symbol_match_indices)-1:
            index_numeral_terminator = numeric_symbol_match_indices[i+1]
            numeral_string = (ocr_string[numeric_symbol_match_indices[i]+1:index_numeral_terminator]
            .translate(mapping_table_numerals))
            ocr_string = (ocr_string[:numeric_symbol_match_indices[i]] +
            numeral_string + ocr_string[index_numeral_terminator:])    
    return ocr_string

#The "transcribe_grade_I_braille()" function will transcribe the 
#Braille characters into printed form and return the corresponding 
#string.
def transcribe_grade_I_braille(
    uppercase_prefix_braille_character,
    decimal_point_braille_character_list,
    thousandths_separator_braille_character_list,
    numeric_fraction_line_braille_character_list,
    braille_character_list,
    ocr_string,
    language_string_lowercased,
    ocr_output_file_format,
    rtf_prolog_text,
    italics_opening_rtf_command_in_braille,
    italics_closing_rtf_command_in_braille,
    caps_opening_rtf_command_in_braille,
    caps_closing_rtf_command_in_braille,
    bold_opening_rtf_command_in_braille,
    bold_closing_rtf_command_in_braille,
    underline_opening_rtf_command_in_braille,
    underline_closing_rtf_command_in_braille,
    smallcaps_opening_rtf_command_in_braille,
    smallcaps_closing_rtf_command_in_braille,
    line_break_rtf_command_in_braille,
    paragraph_break_rtf_command_in_braille,
    page_break_rtf_command_in_braille,
    section_break_rtf_command_in_braille,
    subscript_rtf_command_in_braille,
    superscript_rtf_command_in_braille,
    tab_rtf_command_in_braille,
    left_alignment_rtf_command_in_braille,
    right_alignement_rtf_command_in_braille,
    centered_alignment_rtf_command_in_braille,
    justified_alignment_rtf_command_in_braille,
    do_not_split_this_paragraph_rtf_command_in_braille,
    current_braille_mode,
):
    #The function "process_braille_typeform_indicators()" will turn the English Braille 
    #italics, bold, underline indicators into their respective RTF commands. 
    #It will also deal with the capitalization passage and word indicators.
    #the capitalization symbol indicators will be dealt with in the  
    #"handle_braille_capitalization_symbols()" function.   
    
    #This needs to happen before transcribing the characters from the "braille_character_list"
    #into print form, as the second character of the Bold word typeform indicator ("⠘⠂") 
    #corresponds to a comma ("⠂").
    if language_string_lowercased == "english":        
        ocr_string = process_braille_typeform_indicators(
            ocr_string, 
            ocr_output_file_format,
            rtf_prolog_text)
    
    #The typeform RTF commands (e.g., r"⠸⠡⠊['⠀']?") will be located using the "re.finditer()" 
    #method and will be sliced out to replace them with the character style RTF commands. 
    #When assembling the "ocr_string", the text up to the typeform RTF command 
    #will be added. The character style RTF command is then inserted, followed 
    #by the final portion of the "ocr_string", starting at a number of characters
    #corresponding to the length of the typeform RTF command that was sliced out 
    #passed its index in the string before modifications. The changes are made 
    #in reverse order to prevent indexing issues.
   
    #This takes place regardless of the language, as the user 
    #might have used Braille-encoded RTF commands (e.g., r"⠸⠡⠊['⠀']?").
    
    #Also, this is done with the Braille RTF commands (e.g., r"⠸⠡⠊" instead of r"\i")
    #because upon processing the Braile typeform indicators in the function 
    #"process_braille_typeform_indicators()", some r"\i" would be created in 
    #the character style RTF commands, which would interfere with this task.
    #It also needs to happen before calling the "deal_with_numeric_indicators()"
    #function, as we are looking for the closing RTF zero in Braille ("⠼⠚").
   
    #\cs4: Italics Character Style
    #\cs5: Caps Character Style
    #\cs6: Bold Character Style
    #\cs7: Underline Character Style
    #\cs8: Script Braille Formatting Indicator Character Style
    #\cs9: Smallcaps Character Style
    for opening_rtf_command, closing_rtf_command, character_style_index in [[italics_opening_rtf_command_in_braille, italics_closing_rtf_command_in_braille, 4], [caps_opening_rtf_command_in_braille, caps_closing_rtf_command_in_braille, 5], [bold_opening_rtf_command_in_braille, bold_closing_rtf_command_in_braille, 6], [underline_opening_rtf_command_in_braille, underline_closing_rtf_command_in_braille, 7], [smallcaps_opening_rtf_command_in_braille, smallcaps_closing_rtf_command_in_braille, 9]]:
        ocr_string = apply_character_styles_to_i_caps_b_ul_scaps(
            ocr_string, 
            opening_rtf_command,
            closing_rtf_command,
            character_style_index,
            rtf_prolog_text) 
    
    #The following Braille RTF commands are changed to their transcribed form. 
    #This needs to happen before transcribing the characters from the "braille_character_list"
    #into print form, as the Braille alphabet in other languages might not line up with the 
    #Braille strings encoded in the variables in "nested_list_of_Braille_and_printed_RTF_formatting_commands".
    #As an optional space was captured in the RTF regex patterns (e.g., "⠸⠡⠏⠜['⠀']?") then a space is included 
    #after the printed commands to avoid eating up a space.
    nested_list_of_Braille_and_printed_RTF_formatting_commands = [
        [line_break_rtf_command_in_braille, r"\\line "],
        [paragraph_break_rtf_command_in_braille, r"\\par "],
        [page_break_rtf_command_in_braille, r"\\page "],
        [section_break_rtf_command_in_braille, r"\\sbkpage "],
        [subscript_rtf_command_in_braille, r"\\sub "],
        [superscript_rtf_command_in_braille, r"\\super "],
        [tab_rtf_command_in_braille, r"\\tab "],
        [left_alignment_rtf_command_in_braille, r"\\ql "],
        [right_alignement_rtf_command_in_braille, r"\\qr "],
        [centered_alignment_rtf_command_in_braille, r"\\qc "],
        [justified_alignment_rtf_command_in_braille, r"\\qj "],
        [do_not_split_this_paragraph_rtf_command_in_braille, r"\\keepn "],
    ]
    for braille_string, printed_string in nested_list_of_Braille_and_printed_RTF_formatting_commands:
        ocr_string = re.sub(braille_string, printed_string, ocr_string)
     
    #The "deal_with_numeric_indicators()" function will transcribe 
    #the digits following a numeric mode indicator ("⠼"). This needs 
    #to be done before transcribing the characters from the "braille_character_list"
    #into print form, as "⠌" Braille characters would otherwise be changed to "st"
    #when the extended grade I mode is used.
    ocr_string = deal_with_numeric_indicators(decimal_point_braille_character_list,
        numeric_fraction_line_braille_character_list,
        ocr_string,
        current_braille_mode,
        thousandths_separator_braille_character_list)

    #The Braille characters present at the index zero of the sublists in the 
    #nested list "braille_character_list" will be changed for their transcribed 
    #counterparts at index one.
    for element in braille_character_list:
        ocr_string = re.sub(element[0], element[1], ocr_string)
   
    #When the capitalization symbol indicator "⠠" is encountered, capitalization is
    #applied only to the following letter. In this case, as capitalized letters begin
    #every sentence and are thus so common, the ".upper()" method is applied to the letter
    #instead of framing it with the RTF commands 'r"\caps"' and 'r"\caps0⠀"'. This
    #step is done once all of the indicators for capitalization passages ("⠠⠠⠠") and
    #words ("⠠⠠") have been dealt with.
    ocr_string = handle_braille_capitalization_symbols(ocr_string, uppercase_prefix_braille_character)

    #Any empty Braille cells u"\u2800" will be changed for spaces.
    ocr_string = ocr_string.replace("⠀", " ")

    return ocr_string

#The "transcribe_grade_I_braille_coding_mode()" function will transcribe the 
#Braille characters into printed form when in coding mode and return the 
#corresponding string.
def transcribe_grade_I_braille_coding_mode(
    uppercase_prefix_braille_character,
    decimal_point_braille_character_list,
    numeric_fraction_line_braille_character_list,
    new_line_braille_character, 
    tab_braille_character,
    number_of_spaces_for_tabs,
    braille_character_list,
    ocr_string,
    current_braille_mode):

    #The "deal_with_numeric_indicators()" function will transcribe 
    #the digits following a numeric mode indicator ("⠼"). This needs 
    #to be done before transcribing the characters from the "braille_character_list"
    #into print form, as "⠌" Braille characters would otherwise be changed to "st"
    #when the extended grade I mode is used.
    ocr_string = deal_with_numeric_indicators(decimal_point_braille_character_list,
        numeric_fraction_line_braille_character_list,
        ocr_string,
        current_braille_mode)

    #The Braille characters present at the index zero of the sublists in the 
    #nested list "braille_character_list" will be changed for their transcribed 
    #counterparts at index one.
    for element in braille_character_list:
        ocr_string = re.sub(element[0], element[1], ocr_string)
   
    #When the capitalization symbol indicator "⠠" is encountered, capitalization is
    #applied only to the following letter. In this case, as capitalized letters begin
    #every sentence and are thus so common, the ".upper()" method is applied to the letter
    #instead of framing it with the RTF commands 'r"\caps"' and 'r"\caps0⠀"'. This
    #step is done once all of the indicators for capitalization passages ("⠠⠠⠠") and
    #words ("⠠⠠") have been dealt with.
    ocr_string = handle_braille_capitalization_symbols(ocr_string, uppercase_prefix_braille_character)

    #Any empty Braille cells u"\u2800" will be changed for spaces and sequences of two 
    #or more successive spaces in the resulting string will be changed for a single space.
    
    #This needs to be done before introducing spaces in place of "tab" Braille characters,
    #so as to preserve indentation (successive spaces for indentations would otherwise 
    #be removed in this step).
    ocr_string = re.sub(r"[' ']{2,}", " ", ocr_string.replace("⠀", " "))
    
    #Replace "new_line_braille_character" with carriage returns (r"\n").
    #**IMPORTANT** The new line Braille character should not be found 
    #within the tab Braille character, or else instances of the former 
    #in the latter would automatically be changed to carriage returns 
    #(r"\n"), as the code deals with line breaks before tabs. This 
    #won't happen with the default values though, as they are 
    #both one caracter long and different:
    #    "New Line Braille Character":"⠸"
    #    "Tab Braille Character":"⠳"
    ocr_string = re.sub(new_line_braille_character, r"\n", ocr_string)

    #Any spaces after a carriage return (r"\n") will be removed 
    #so as to avoid indentation issues in Python code. This needs 
    #to be done before changing the tabs to spaces, because these 
    #would be removed if they were after a carriage return.
    ocr_string = re.sub(r"\n[ ]+", r"\n", ocr_string)

    #Replace tab Braille characters for a total of "number_of_spaces_for_tabs" spaces.
    ocr_string = re.sub(tab_braille_character, " "*number_of_spaces_for_tabs, ocr_string)
    
    return ocr_string

#If the current key "key_string" is absent from the Braille JSON dictionary,
#then the code will exit the application while printing the "missing_key_string" 
#on-screen, otherwise its value will be returned.

#When checking for duplicate Braille character labels, the formatting elements such 
#as the opening and closing bold typeform indicators also need to be included, which 
#are stored in the list "braille_formatting_elements_list".
def get_value_from_braille_json_dictionary_nested_dictionary(
braille_json_dictionary_nested_dictionary, 
key_string, 
braille_formatting_elements_list,
current_braille_mode
):
    if key_string in braille_json_dictionary_nested_dictionary:
        value_string = braille_json_dictionary_nested_dictionary[key_string]
        #We do not want to append the value of the number 
        #of spaces that will replace tab characters, as it 
        #would be an integer and not a string.
        if isinstance(value_string, str):
            braille_formatting_elements_list.append(value_string)
        return value_string, braille_formatting_elements_list
    else:
        #The function "get_terminal_dimensions()" will return the number of columns 
        #and rows in the console, to allow to properly format the text and dividers.
        columns, lines = get_terminal_dimensions()
        
        missing_key_string = "\n" + textwrap.fill(f"Please add the '{key_string}' key to the '{current_braille_mode + ".json"}' JSON file and launch the application again (see the README file for more details on the JSON files).", width=columns) + "\n"     

        print(missing_key_string)
        input(press_any_key_string)
        sys.exit(1) 

#The function "check_braille_formatting_elements_list_for_ambiguities()" will check if 
#some values within "braille_formatting_elements_list" are found within other elements 
#in this list, which could lead to to substitutions within RTF commands. It will provide 
#all of the pairs of ambiguous formatting elements to the user so that they could fix 
#the Braille JSON file.
def check_braille_formatting_elements_list_for_ambiguities(braille_formatting_elements_list, current_braille_mode):
    set_of_ambiguous_braille_formatting_elements = set()
    for element_under_investigation in braille_formatting_elements_list:
        for element in braille_formatting_elements_list:
            #The condition '"⠼⠚" not in element' is to avoid having elements flagged as ambiguous 
            #if they are opening and closing RTF commands such as the Braille versions of "\i" and "\i0",
            #where "⠼⠚" means 0.
            if element_under_investigation != element and element_under_investigation in element and "⠼⠚" not in element:
                set_of_ambiguous_braille_formatting_elements.add((element_under_investigation, element))
    if set_of_ambiguous_braille_formatting_elements:
        #The function "get_terminal_dimensions()" will return the number of columns 
        #and rows in the console, to allow to properly format the text and dividers.
        columns, lines = get_terminal_dimensions()
        
        missing_key_string = "\n" + textwrap.fill(f"The following pairs of keys in the \"{current_braille_mode + ".json"}\" JSON file are ambiguous, in that one of them is found in the other, which could lead to substitutions within RTF commands. Please correct these ambiguities in the JSON file and launch the application again (see the README file for more details on the JSON files).", width=columns) + "\n"     

        print(missing_key_string)

        for element in set_of_ambiguous_braille_formatting_elements:
            print(f"\"{element}\"")

        input(press_any_key_string)
        sys.exit(1)    


#The function "get_braille_json_data()" will create a Braille JSON
#file corresponding to the current Braille mode if it is absent from 
#the root folder, and open it to retrieve the Braille JSON dictionary 
#and language string that is the key to the nested JSON dictionary 
#containing the formatting and Braille character list data.
def get_braille_json_data(current_braille_mode):        

    if current_braille_mode == grade_I_braille_mode_string:
        braille_json_dictionary_path = grade_I_braille_mode_json_dictionary_path
        default_braille_json_dictionary = grade_I_braille_mode_default_json_dictionary
    elif current_braille_mode == extended_grade_I_braille_mode_string:
        braille_json_dictionary_path = extended_grade_I_braille_mode_json_dictionary_path
        default_braille_json_dictionary = extended_grade_I_braille_mode_default_json_dictionary
    elif current_braille_mode == coding_braille_mode_string:
        braille_json_dictionary_path = coding_braille_mode_json_dictionary_path
        default_braille_json_dictionary = coding_braille_mode_default_json_dictionary
        
    #If the Braille JSON file doesn't already exist, then it
    #will be created from the corresponding default data.
    
    #The "load_json_file()" function will create a JSON file if 
    #one isn't already there or of it is not properly formed.
    braille_json_dictionary = load_json_file(braille_json_dictionary_path, default_braille_json_dictionary)
    language_string_lowercased = list(braille_json_dictionary.keys())[0].lower()
    
    return braille_json_dictionary, language_string_lowercased


#The function "get_list_average_and_standard_deviation()" will return 
#the average and standard deviation for a list of numbers.
def get_list_average_and_standard_deviation(list_of_numbers):

    len_list_of_numbers = len(list_of_numbers)
    list_average = sum(list_of_numbers)/len_list_of_numbers

    sum_of_squares_of_difference_to_average = 0
    for number in list_of_numbers:
        sum_of_squares_of_difference_to_average += math.pow((number - list_average), 2)
    
    list_standard_deviation = math.sqrt(sum_of_squares_of_difference_to_average/len_list_of_numbers)
    
    return list_average, list_standard_deviation


#The "perform_ocr_on_scans()" function will process the Braille writing
#scans placed in the "Scans" folder and output a digitized file (RTF, TXT or code file).
def perform_ocr_on_scans(json_settings_dictionary, json_default_settings_dictionary):
    #===================================================================================
    #SEGMENTATION CODE
    #===================================================================================
    #The function "get_terminal_dimensions()" will return the number of columns 
    #and rows in the console, to allow to properly format the text and dividers.
    columns, lines = get_terminal_dimensions()

    #If either the "Scans" subfolder is missing, or if it doesn't contain any JPEG scans,
    #then the folder will be created if needed and the code will exit the application while 
    #printing the "missing_scans_string" on-screen.
    missing_scans_string = "\n" + textwrap.fill("Please add one or more JPEG scans in the 'Scans' subfolder of the BrailleReader folder and launch the application again.", width=columns) + "\n"     

    if not os.path.exists(scans_folder_path):
        os.mkdir(scans_folder_path) 
        print(missing_scans_string)
        input(press_any_key_string)
        sys.exit(1)

    #The function "get_user_settings()" will retrieve the current settings from the 
    #"json_settings_dictionary" and store them into some variables that will be returned.
    #If any of these values are invalid, the default setting found in the dictionary 
    #"json_default_settings_dictionary" will be used instead.
    (
        scan_dpi,
        brightness_level,
        contrast_level,
        paper_color_filter_threshold,
        current_US_Letter_or_A4_format_string,
        braille_cell_line_pixel_width,
        braille_cell_line_color_rgb_tuple_string,
        page_numbers_text_color_rgb_tuple_string,
        number_of_standard_deviations_for_detecting_dots,
        generate_notebook_pages_in_duplex_mode,
        number_of_pages,
        starting_page_number,
        do_write_page_numbers,
        page_numbers_font_size,
        page_numbers_font,
        is_A4_format_selected,
        template_pixel_width_at_300_dpi,
        template_pixel_height_at_300_dpi,
        scan_dpi_correction_factor,
        bottom_y_coordinate_for_scanning_for_black_squares,
        pdf_quality_percentage,
        ocr_output_file_format, 
        is_auto_collate_mode_on,
        current_braille_mode
    ) = (
        get_user_settings(json_settings_dictionary, 
        json_default_settings_dictionary))

    #=======================================================================================================
    #GATHERING SCAN IMAGE FILES AND DEALING WITH PAGE INTERLEAVING WHEN SCANNED IN SIMPLEX MODE
    #=======================================================================================================
    OCR_text_file_name = None
        
    #The list "JPEG_file_name" is populated with the paths for the scan images,
    #intercalating the back pages after the front pages (if applicable).
    JPEG_file_names = []
    
    #If the JPEG files were scanned in simplex mode ("is_auto_collate_mode_on == True"), then 
    #the user has first scanned the right-hand pages, retrieved the stack of pages 
    #and has then scanned the left-hand pages, where the first scanned left-hand 
    #page is the flip side of the last scanned right-hand page. As such, after 
    #sorting the JPEG file names in ascending order, the pages need to be interleaved 
    #by the code in order to generate OCR predictions in the same order than the 
    #pages were originally handwritten.
    if is_auto_collate_mode_on:
        
        #The list "JPEG_file_names" is populated with the ".jpg" file names in
        #the "Training&Validation Data" folder.The list is sorted in ascending order 
        #using the key provided by the function "return_file_name_suffix_integer()",
        #which returns the integer-casted value of the sequence of one or more digits 
        #preceding the ".jpg" file extension, or zero if there are no such sequences
        #in the file name. This will allow the "sorted()" method to sort padded 
        #(e.g., "my_file-0001.jpg") or non-padded (e.g., "my_file-1") file names,
        #provided that the numbering pattern is uniform throughout the files.
        #This will prevent "my_file-10.jpg" from appearing before "my_file-2.jpg"
        #in the sorted list.
        front_JPEG_file_names = ([file_name for file_name in sorted(os.listdir(os.path.join(cwd,
        scans_folder_name)), key=return_file_name_suffix_integer) if (file_name[:4].lower()!="back" and file_name[-4:] == ".jpg")])

        #The code is generating cropped character images from the image files listed
        #in the "JPEG_file_names" list and store them in an image folder. These cropped
        #character images will be deleted further on in the code (see comments below)
        #and the image folder name is extracted from the first image name in the
        #"JPEG_file_names" list, including all characters up to the last hyphen
        #(e.g. "Alice's Adventures in Wonderland Chapter 1-0001.jpg" would
        #give the following extracted name: "Alice's Adventures in Wonderland Chapter 1")

        if front_JPEG_file_names not in [None, []]:
            OCR_text_file_name = re.findall(r"(.+?)[- _]*[\d]*.jpg$", front_JPEG_file_names[0])[0]

        #The list "back_JPEG_file_names" is populated with the ".jpg" file names in
        #the "scans_folder_name" folder.
        back_JPEG_file_names = ([file_name for file_name in sorted(os.listdir(os.path.join(cwd,
        scans_folder_name)), key=return_file_name_suffix_integer) if (file_name[:4].lower()=="back" and file_name[-4:] == ".jpg")])

        if front_JPEG_file_names in [None, []] and back_JPEG_file_names in [None, []]:
            print(missing_scans_string)
            input(press_any_key_string)
            sys.exit(1)
        elif not OCR_text_file_name and back_JPEG_file_names not in [None, []]:
            OCR_text_file_name = re.findall(r"(.+?)[- _]*[\d]*.jpg$", back_JPEG_file_names[0])[0]
            
            #If the file name is prefixed with "back", then the prefix will 
            #be sliced off to get the actual file name, including any separator 
            #such as a space, hyphen, underscore or "+" sign that act as file name 
            #separators.           
            if len(OCR_text_file_name) >= 6 and OCR_text_file_name[:5].lower() in ["back ", "back-", "back_", "back+"]:
                OCR_text_file_name = OCR_text_file_name[5:].strip()
            elif len(OCR_text_file_name) >= 5 and OCR_text_file_name[:4].lower() == "back":
                OCR_text_file_name = OCR_text_file_name[4:].strip()
        #If there are right-hand pages ("front_JPEG_file_names not in [None, []]")
        #and there are left-hand pages ("back_JPEG_file_names not in [None, []]") and 
        #there are more right-hand pages than left-hand pages, then the code will start 
        #collating the pages from the first right-hand page, alternating between right-hand 
        #and left-hand pages. A "try/except" statement is included in when dealing with 
        #the left-hand pages, in case there are no more of these.
        if (front_JPEG_file_names not in [None, []] and back_JPEG_file_names not in [None, []] and
        len(front_JPEG_file_names) >= len(back_JPEG_file_names)):
            #The counter "back_page_index", initialized to -1 for 
            #the last index of "back_JPEG_file_names", will be 
            #decremented with each iteration of the "for" loop,
            #as the stack of pages was flipped when scanning the 
            #"back" pages, so the flip side of the first page is 
            #actually at the bottom of the stack of "back" pages.
            back_page_index = -1
            for i in range(len(front_JPEG_file_names)):
                JPEG_file_names.append(front_JPEG_file_names[i])
                try:
                    JPEG_file_names.append(back_JPEG_file_names[back_page_index])
                    back_page_index -= 1
                except IndexError:
                    pass
        #If there are right-hand pages ("front_JPEG_file_names not in [None, []]")
        #and there are left-hand pages ("back_JPEG_file_names not in [None, []]") and 
        #there are less right-hand pages than left-hand pages, then the code will start 
        #collating the pages from the first right-hand page, alternating between right-hand 
        #and left-hand pages. A "try/except" statement is included in when dealing with 
        #the right-hand pages, in case there are no more of these.
        elif (front_JPEG_file_names not in [None, []] and back_JPEG_file_names not in [None, []] and
        len(front_JPEG_file_names) < len(back_JPEG_file_names)):
            for i in range(len(back_JPEG_file_names)):
                try:
                    JPEG_file_names.append(front_JPEG_file_names[i])
                except IndexError:
                    pass
                JPEG_file_names.append(back_JPEG_file_names[back_page_index])
                back_page_index -= 1
        #If there are only right-facing pages, then these will be appended in order 
        #to the list "JPEG_file_names"
        elif front_JPEG_file_names not in [None, []] and back_JPEG_file_names in [None, []]:
            for i in range(len(front_JPEG_file_names)):
                JPEG_file_names.append(front_JPEG_file_names[i])
        #As only back side pages will be scanned, we can proceed in increasing page order.
        elif front_JPEG_file_names in [None, []] and back_JPEG_file_names not in [None, []]:
            for i in range(len(back_JPEG_file_names)):
                JPEG_file_names.append(back_JPEG_file_names[i])
    #If the JPEG files were scanned in duplex mode, then all of the pages (front and back)
    #were numbered successively, so no interleaving is requred and the file names are simply 
    #sorted in ascending order using the key provided by the function "return_file_name_suffix_integer()"
    else: 
        #The list "JPEG_file_names" is populated with the ".jpg" file names in
        #the "Training&Validation Data" folder.The list is sorted in ascending order 
        #using the key provided by the function "return_file_name_suffix_integer()",
        #which returns the integer-casted value of the sequence of one or more digits 
        #preceding the ".jpg" file extension, or zero if there are no such sequences
        #in the file name. This will allow the "sorted()" method to sort padded 
        #(e.g., "my_file-0001.jpg") or non-padded (e.g., "my_file-1") file names,
        #provided that the numbering pattern is uniform throughout the files.
        #This will prevent "my_file-10.jpg" from appearing before "my_file-2.jpg"
        #in the sorted list.
        JPEG_file_names = ([file_name for file_name in sorted(os.listdir(os.path.join(cwd,
        scans_folder_name)), key=return_file_name_suffix_integer) if file_name[-4:] == ".jpg"])
        if JPEG_file_names in [None, []]:
            print(missing_scans_string)
            input(press_any_key_string)
            sys.exit(1)
        else:
            OCR_text_file_name = re.findall(r"(.+?)[- _]*[\d]*.jpg$", JPEG_file_names[0])[0]
    
    if JPEG_file_names == []:
        print(missing_scans_string)
        input(press_any_key_string)
        sys.exit(1)
    #=======================================================================================================

    #If either the "Blank Braille Cell Grid Scan" subfolder within the "Scans" subfolder is missing, or 
    #if it doesn't contain any JPEG scans, then the folder will be created if needed and the code will 
    #exit the application while printing the "missing_blank_braille_sheet_scan_string" on-screen.
    missing_blank_braille_sheet_scan_string = "\n" + textwrap.fill(f"Please add a single JPEG scan of your blank Braille sheet (an odd-numbered notebook page, with the gutter margin on the left-hand side and nothing written in it) in the '{blank_grid_folder_name}' subfolder of the '{scans_folder_name}' subfolder of the BrailleReader folder and launch the application again.", width=columns) + "\n"     

    if not os.path.exists(blank_grid_folder_path):
        os.makedirs(blank_grid_folder_path) 
        print(missing_blank_braille_sheet_scan_string)
        input(press_any_key_string)
        sys.exit(1)

    #The list "blank_grid_JPEG_file_names" is populated with the ".jpg" file names in
    #the "Blank Braille Cell Grid Scan" subfolder of the "Scans" subfolder. The list 
    #is sorted in ascending order using the key provided by the function "return_file_name_suffix_integer()",
    #which returns the integer-casted value of the sequence of one or more digits 
    #preceding the ".jpg" file extension, or zero if there are no such sequences
    #in the file name. This will allow the "sorted()" method to sort padded 
    #(e.g., "my_file-0001.jpg") or non-padded (e.g., "my_file-1") file names,
    #provided that the numbering pattern is uniform throughout the files.
    #This will prevent "my_file-10.jpg" from appearing before "my_file-2.jpg"
    #in the sorted list.
    blank_grid_JPEG_file_names = ([file_name for file_name in sorted(os.listdir(blank_grid_folder_path), 
        key=return_file_name_suffix_integer) if file_name[-4:] == ".jpg"])

    if len(blank_grid_JPEG_file_names) != 1:
        print(missing_blank_braille_sheet_scan_string)
        input(press_any_key_string)
        sys.exit(1) 
    
    #The "get_black_square_measurements_in_template()" function will calculate various 
    #coordinates and distances pertaining to the black squares in the template at 
    #300 dpi and return them.
    (top_y_black_squares_in_template,
    bottom_y_black_squares_in_template,
    grid_top_y_in_template,
    horizontal_pixel_distance_between_center_of_the_black_squares_template,
    black_squares_center_y_template,
    vertical_pixel_distance_between_center_of_the_black_squares_and_top_of_grid_template
    ) = get_black_square_measurements_in_template(template_pixel_width_at_300_dpi)
        
    #The image is loaded using the "cv2.imread" method.
    blank_grid_scan_image = cv2.imread(os.path.join(blank_grid_folder_path, blank_grid_JPEG_file_names[0]), flags=cv2.IMREAD_GRAYSCALE) 
    
    #The function "find_squares_and_segment_scan()" will first find the
    #coordinates of the black squares by calling the "find_black_squares()"
    #function. The canvas will be rotated if a tilt was detected, and then 
    #the slicing area in each square cell of the Braille cell grid will be appended 
    #to the "list_of_x_y_cell_segmentation_coordinates" list in the "segment_scan()"
    #function. Finally, the segmentation results will be drawn onto a copy of the scans 
    #to convey the results to the user.
    list_of_x_y_cell_segmentation_coordinates, scan_image = find_squares_and_segment_scan(
        blank_grid_scan_image,
        blank_grid_JPEG_file_names[0],
        blank_grid_folder_path,
        excluded_border_pixels, 
        bottom_y_coordinate_for_scanning_for_black_squares,
        template_pixel_width_at_300_dpi,
        scan_dpi_correction_factor,
        horizontal_pixel_distance_between_center_of_the_black_squares_template,
        vertical_pixel_distance_between_center_of_the_black_squares_and_top_of_grid_template,
        brightness_level,
        contrast_level,
        paper_color_filter_threshold,
        is_A4_format_selected,
        page_numbers_font)
    
    #The function "get_braille_subcell_average_grayscale_values()" will cycle through every
    #Braille cell of every nested list in "list_of_x_y_cell_segmentation_coordinates" representing 
    #the different rows on the notebook page scan and split it further into six square subcells 
    #where the dots may be present. It will then calculate the average grayscale value for each 
    #subcell within a Braille cell and return a nested list of the results in the following 
    #format: [[[row_1_braille_cell_1_subcell_1, row_1_braille_cell_1_subcell_2, row_1_braille_cell_1_subcell_3, 
    #       row_1_braille_cell_1_subcell_4, row_1_braille_cell_1_subcell_5, row_1_braille_cell_1_subcell_6], 
    #
    #       [row_1_braille_cell_2_subcell_1, row_1_braille_cell_2_subcell_2, row_1_braille_cell_2_subcell_3, 
    #       row_1_braille_cell_2_subcell_4, row_1_braille_cell_2_subcell_5, row_1_braille_cell_2_subcell_6],

    #       etc.. ]]
    list_of_braille_subcell_average_grayscale_values = get_braille_subcell_average_grayscale_values(scan_image, list_of_x_y_cell_segmentation_coordinates)
    
    #The "flattened_list_of_subcell_average_grayscale_values" list contains the 
    #list of all subcell grayscale values, for all Braille cell of every row.
    #It will be used to calculate the average empty subcell grayscale value. 
    flattened_list_of_subcell_average_grayscale_values = [
        subcell_grayscale_value for row in list_of_braille_subcell_average_grayscale_values 
        for braille_cell in row for subcell_grayscale_value in braille_cell
        ] 
    
    #The function "get_list_average_and_standard_deviation()" will return 
    #the average and standard deviation for a list of numbers.
    average_blank_subcell_grayscale_value, standard_deviation_blank_subcell_grayscale_values = (
        get_list_average_and_standard_deviation(flattened_list_of_subcell_average_grayscale_values))
    
    #The grayscale threshold below which Braille dots are detected is calculated 
    #by subtracting 'Braille Dot Detection Multiplier' times the standard deviation
    #from the mean.
    grayscale_threshold_below_which_dots_are_detected = average_blank_subcell_grayscale_value - number_of_standard_deviations_for_detecting_dots * standard_deviation_blank_subcell_grayscale_values
    
    len_JPEG_file_names = len(JPEG_file_names)
    
    #The function "get_terminal_dimensions()" will return the number of columns 
    #and rows in the console, to allow to properly format the text and dividers.
    columns, lines = get_terminal_dimensions()
    
    print("\n" + "=" * columns)
    print(textwrap.fill("Distribution of the Braille empty subcell grayscale values of the blank notebook scan:", width = columns))
    print("=" * columns)
    print(textwrap.fill(f"- Average: {round(average_blank_subcell_grayscale_value, 2)}", width = columns))
    print(textwrap.fill(f"- Standard Deviation: {round(standard_deviation_blank_subcell_grayscale_values, 2)}", width = columns))
    print(textwrap.fill(f"- Provided that it is a normal distribution spanning 3 standard deviations on either side of the mean, the grayscale values for the blank notebook pages should span from: {round(average_blank_subcell_grayscale_value - 3*standard_deviation_blank_subcell_grayscale_values, 2)} to {round(average_blank_subcell_grayscale_value + 3*standard_deviation_blank_subcell_grayscale_values, 2)}", width = columns))
    
    print("\n" + textwrap.fill(f"Therefore, any subcells in the scans of your written pages that have grayscale values darker (lower) than {round(grayscale_threshold_below_which_dots_are_detected, 2)} will be registered as Braille dots (which corresponds to the average minus 'Braille Dot Detection Multiplier' times the standard deviation).", width = columns))
    print("=" * columns)
    
    print("\n\n" + textwrap.fill(f"Currently processing a total of {len_JPEG_file_names} JPEG scan{'s' * (len_JPEG_file_names > 1)}:", width = columns))
    print("")
    
    #The variable "complete_string_of_braille_characters" will store the string of 
    #Braille characters from the OCR step for all JPEG scans found in the "Scans" folder.    
    complete_string_of_braille_characters = ""
    #The list "list_of_braille_subcell_average_grayscale_values_below_threshold"
    #will hold the average grayscale value for all pixels in every subcell that 
    #fell below the threshold for Braille dot detection. It will be used to calculate 
    #the average and standard deviation of the distribution of grayscale values that 
    #met the condition for Braille dot detection, which will help the user in selecting 
    #a value for 'Braille Dot Detection Multiplier'.
    list_of_braille_subcell_average_grayscale_values_below_threshold = []
    
    #Each JPEG scan within the "Scans" folder is submitted to segmentation 
    #and the detected Braille characters will be appended to the string 
    #"complete_string_of_braille_characters". 
    with alive_bar(len_JPEG_file_names) as bar:
        for i in range(len_JPEG_file_names):
            
            #The image is loaded using the "cv2.imread" method.
            braille_jpeg_scan_image = cv2.imread(os.path.join(scans_folder_path, JPEG_file_names[i]), flags=cv2.IMREAD_GRAYSCALE) 
        
            #The function "find_squares_and_segment_scan()" will first find the
            #coordinates of the black squares by calling the "find_black_squares()"
            #function. The canvas will be rotated if a tilt was detected, and then 
            #the slicing area in each square cell of the Braille cell grid will be appended 
            #to the "list_of_x_y_cell_segmentation_coordinates" list in the "segment_scan()"
            #function. Finally, the segmentation results will be drawn onto a copy of the scans 
            #to convey the results to the user.
            list_of_x_y_cell_segmentation_coordinates, scan_image = find_squares_and_segment_scan(
                braille_jpeg_scan_image,
                JPEG_file_names[i],
                scans_folder_path,
                excluded_border_pixels, 
                bottom_y_coordinate_for_scanning_for_black_squares,
                template_pixel_width_at_300_dpi,
                scan_dpi_correction_factor,
                horizontal_pixel_distance_between_center_of_the_black_squares_template,
                vertical_pixel_distance_between_center_of_the_black_squares_and_top_of_grid_template,
                brightness_level,
                contrast_level,
                paper_color_filter_threshold,
                is_A4_format_selected,
                page_numbers_font)
                
            #The function "get_braille_subcell_average_grayscale_values()" will cycle through every
            #Braille cell of every nested list in "list_of_x_y_cell_segmentation_coordinates" representing 
            #the different rows on the notebook page scan and split it further into six square subcells 
            #where the dots may be present. It will then calculate the average grayscale value for each 
            #subcell within a Braille cell and return a nested list of the results in the following 
            #format: [[[row_1_braille_cell_1_subcell_1, row_1_braille_cell_1_subcell_2, row_1_braille_cell_1_subcell_3, 
            #       row_1_braille_cell_1_subcell_4, row_1_braille_cell_1_subcell_5, row_1_braille_cell_1_subcell_6], 
            #
            #       [row_1_braille_cell_2_subcell_1, row_1_braille_cell_2_subcell_2, row_1_braille_cell_2_subcell_3, 
            #       row_1_braille_cell_2_subcell_4, row_1_braille_cell_2_subcell_5, row_1_braille_cell_2_subcell_6],

            #       etc.. ]]
            list_of_braille_subcell_average_grayscale_values = get_braille_subcell_average_grayscale_values(scan_image, list_of_x_y_cell_segmentation_coordinates)

            #Every subcell of every Braille cell of every row will be screened 
            #to see if that subcell's grayscale value falls below the threshold 
            #for Braille dot detection. As the subcell grayscale values were 
            #added in the same order in which Braille dots are labeled (1, 2, 3 
            #in the left column and then 4, 5, and 6 in the right column) then 
            #the Braille character may be designated by a string of Braille 
            #dots corresponding to the subcell index plus one (as the "j" 
            #index is zero-indexed). The "braille_cell_dot_string" string
            #will be used to get the actual Braille character corresponding 
            #to that Braille cell by accessing the dictionary of Braille cell 
            #dot strings  keys to unicode Braille character values 
            #"dictionary_of_braille_cell_dot_string_keys_to_braille_character_values_for_all_64_characters".
            flattened_list_of_braille_character_dot_patterns_in_string_form = []
            for row in list_of_braille_subcell_average_grayscale_values:  
                for braille_cell in row:
                    braille_cell_dot_string = ""
                    for j in range(len(braille_cell)):
                        #If the current subcell's average grayscale value falls below the threshold 
                        #"grayscale_threshold_below_which_dots_are_detected", then a dot is detected 
                        #in that subcell at the dot number "j+1" (as the loop iterator "j" is zero-indexed).
                        if braille_cell[j] < grayscale_threshold_below_which_dots_are_detected:
                            braille_cell_dot_string += str(j+1)
                            #The list "list_of_braille_subcell_average_grayscale_values_below_threshold"
                            #will hold the average grayscale value for all pixels in every subcell that 
                            #fell below the threshold for Braille dot detection. It will be used to calculate 
                            #the average and standard deviation of the distribution of grayscale values that 
                            #met the condition for Braille dot detection, which will help the user in selecting 
                            #a value for 'Braille Dot Detection Multiplier'.
                            list_of_braille_subcell_average_grayscale_values_below_threshold.append(braille_cell[j])
                    #If no dots were detected in this Braille cell, then the value of 
                    #"braille_cell_dot_string" would still be an empty string and 
                    #the empty Braille cell placeholder string will be appended to 
                    #the list instead.
                    if braille_cell_dot_string == "":
                        flattened_list_of_braille_character_dot_patterns_in_string_form.append(empty_braille_cell_placeholder_string)
                    else:
                        flattened_list_of_braille_character_dot_patterns_in_string_form.append(braille_cell_dot_string)
            
            #The variable "complete_string_of_braille_characters" will store the string of 
            #Braille characters from the OCR step for all JPEG scans found in the "Scans" folder.
            for braille_cell_dot_string in flattened_list_of_braille_character_dot_patterns_in_string_form:
                complete_string_of_braille_characters += dictionary_of_braille_cell_dot_string_keys_to_braille_character_values_for_all_64_characters[braille_cell_dot_string]
                
            bar()
    
    #The list "list_of_braille_subcell_average_grayscale_values_below_threshold"
    #will hold the average grayscale value for all pixels in every subcell that 
    #fell below the threshold for Braille dot detection. It will be used to calculate 
    #the average and standard deviation of the distribution of grayscale values that 
    #met the condition for Braille dot detection, which will help the user in selecting 
    #a value for 'Braille Dot Detection Multiplier'.
    
    #The function "get_list_average_and_standard_deviation()" will return 
    #the average and standard deviation for a list of numbers.
    (average_braille_subcell_grayscale_value_below_threshold, 
    standard_deviation_braille_subcell_grayscale_value_below_threshold) = (
        get_list_average_and_standard_deviation(list_of_braille_subcell_average_grayscale_values_below_threshold))
    
    #The function "get_terminal_dimensions()" will return the number of columns 
    #and rows in the console, to allow to properly format the text and dividers.
    columns, lines = get_terminal_dimensions()
    
    print("\n" + "=" * columns)
    print(textwrap.fill("Distribution of the grayscale values of the Braille subcells in which a Braille dot was detected:", width = columns))
    print("=" * columns)
    print(textwrap.fill(f"- Average: {round(average_braille_subcell_grayscale_value_below_threshold, 2)}", width = columns))
    print(textwrap.fill(f"- Standard Deviation: {round(standard_deviation_braille_subcell_grayscale_value_below_threshold, 2)}", width = columns))
    
    #The darkest grayscale value of the distribution of grayscale values for the subcells in which 
    #a Braille dot was detected is calculated by subtracting three standard deviations from the 
    #average of that distribution.
    darkest_grayscale_value = round(average_braille_subcell_grayscale_value_below_threshold - 3*standard_deviation_braille_subcell_grayscale_value_below_threshold, 2)
    #The lightest grayscale value of the distribution of grayscale values for the subcells in which 
    #a Braille dot was detected is calculated by adding three standard deviations from the 
    #average of that distribution.
    lightest_grayscale_value = round(average_braille_subcell_grayscale_value_below_threshold + 3*standard_deviation_braille_subcell_grayscale_value_below_threshold, 2)
    
    print(textwrap.fill(f"- Provided that it is a normal distribution spanning 3 standard deviations on either side of the mean, the grayscale values for detected Braille dot subcells should span from: {darkest_grayscale_value} to {lightest_grayscale_value}", width = columns))
    
    print("\n" + textwrap.fill(f"Therefore, the lightest (highest) grayscale value of the subcells that fell below the threshold would correspond to a 'Braille Dot Detection Multiplier' setting of {round((average_blank_subcell_grayscale_value - lightest_grayscale_value)/standard_deviation_blank_subcell_grayscale_values, 2)} blank notebook page standard deviations (current setting: {number_of_standard_deviations_for_detecting_dots}).", width = columns))
    print("=" * columns)
    
    print("\n\n" + textwrap.fill(f"Done processing the scan data, now transcribing the Braille into print form.", width = columns))
    
    #=========================================================================================================
    #LOADING LANGUAGE JSON DICTIONARY AND RTF PROLOG STRING
    #=========================================================================================================
    #The function "get_braille_json_data()" will create a Braille JSON
    #file corresponding to the current Braille mode if it is absent from 
    #the root folder, and open it to retrieve the Braille JSON dictionary 
    #and language string that is the key to the nested JSON dictionary 
    #containing the formatting and Braille character list data.
    braille_json_dictionary, language_string_lowercased = get_braille_json_data(current_braille_mode)
    
    with open(rtf_prolog_file_name, "r", encoding="utf-8") as f:
        rtf_prolog_text = f.read()
    
    #=========================================================================================================
    #TRANSCRIBING BRAILLE CHARACTERS
    #=========================================================================================================
    #The nested dictionary within the "braille_json_dictionary" is stored 
    #in the "braille_json_dictionary_nested_dictionary" variable.
    braille_json_dictionary_nested_dictionary = list(braille_json_dictionary.values())[0]
    
    #When checking for duplicate Braille character labels, the formatting elements such 
    #as the opening and closing bold typeform indicators also need to be included, which 
    #are stored in the list "braille_formatting_elements_list".
    braille_formatting_elements_list = []
    
    #If the current key "key_string" is absent from the Braille JSON dictionary,
    #then the code will exit the application while printing the "missing_key_string" 
    #on-screen, otherwise its value will be returned.
    typos_braille_designator, braille_formatting_elements_list = get_value_from_braille_json_dictionary_nested_dictionary(braille_json_dictionary_nested_dictionary, "Typos Braille Designator", braille_formatting_elements_list, current_braille_mode)
    uppercase_prefix_braille_character, braille_formatting_elements_list = get_value_from_braille_json_dictionary_nested_dictionary(braille_json_dictionary_nested_dictionary, "Uppercase Prefix", braille_formatting_elements_list, current_braille_mode)
    decimal_point_braille_character_list, braille_formatting_elements_list = get_value_from_braille_json_dictionary_nested_dictionary(braille_json_dictionary_nested_dictionary, "Decimal Point Character", braille_formatting_elements_list, current_braille_mode)    
    numeric_fraction_line_braille_character_list, braille_formatting_elements_list = get_value_from_braille_json_dictionary_nested_dictionary(braille_json_dictionary_nested_dictionary, "Numeric Fraction Line", braille_formatting_elements_list, current_braille_mode)
    #A different subset of Braille JSON keys is used when in coding Braille mode.
    if current_braille_mode == coding_braille_mode_string:
        #If the current key "key_string" is absent from the Braille JSON dictionary,
        #then the code will exit the application while printing the "missing_key_string" 
        #on-screen, otherwise its value will be returned.
        ocr_output_file_format, braille_formatting_elements_list = get_value_from_braille_json_dictionary_nested_dictionary(braille_json_dictionary_nested_dictionary, "Code File Extension", braille_formatting_elements_list, current_braille_mode)
        new_line_braille_character, braille_formatting_elements_list = get_value_from_braille_json_dictionary_nested_dictionary(braille_json_dictionary_nested_dictionary, "New Line Braille Character", braille_formatting_elements_list, current_braille_mode)
        tab_braille_character, braille_formatting_elements_list = get_value_from_braille_json_dictionary_nested_dictionary(braille_json_dictionary_nested_dictionary, "Tab Braille Character", braille_formatting_elements_list, current_braille_mode)
        number_of_spaces_for_tabs, braille_formatting_elements_list = get_value_from_braille_json_dictionary_nested_dictionary(braille_json_dictionary_nested_dictionary, "Number of Spaces for Tabs", braille_formatting_elements_list, current_braille_mode)
        
        #If the value of "number_of_spaces_for_tabs" is invalid, or lesser than one, 
        #then the default value of 4 will be used instead. 
        if not is_valid_positive_non_zero_int_or_float(number_of_spaces_for_tabs):
            #The default number of spaces that Braille tab characters 
            #will be replaced by in the coding Braille mode is set to 4.
            number_of_spaces_for_tabs = default_number_of_spaces_for_tabs
        #Otherwise its value will be casted to an integer in case it was a float value.
        else:
            number_of_spaces_for_tabs = round(number_of_spaces_for_tabs)
    #This "else" statement will extract the Braille typeform indicators
    #and RTF commands from the JSON files when in Grade I Braille Mode 
    #or Extended Grade I Braille Mode.
    else:
        #If the current key "key_string" is absent from the Braille JSON dictionary,
        #then the code will exit the application while printing the "missing_key_string" 
        #on-screen, otherwise its value will be returned.
        
        #When checking for duplicate Braille character labels, the formatting elements such 
        #as the opening and closing bold typeform indicators also need to be included, which 
        #are stored in the list "braille_formatting_elements_list".
        thousandths_separator_braille_character_list, braille_formatting_elements_list = get_value_from_braille_json_dictionary_nested_dictionary(braille_json_dictionary_nested_dictionary, "Thousandths Separator Character", braille_formatting_elements_list, current_braille_mode)
        italics_opening_rtf_command_in_braille, braille_formatting_elements_list = get_value_from_braille_json_dictionary_nested_dictionary(braille_json_dictionary_nested_dictionary, "Italics Opening RTF Command in Braille", braille_formatting_elements_list,current_braille_mode)
        italics_closing_rtf_command_in_braille, braille_formatting_elements_list = get_value_from_braille_json_dictionary_nested_dictionary(braille_json_dictionary_nested_dictionary, "Italics Closing RTF Command in Braille", braille_formatting_elements_list, current_braille_mode)
        caps_opening_rtf_command_in_braille, braille_formatting_elements_list = get_value_from_braille_json_dictionary_nested_dictionary(braille_json_dictionary_nested_dictionary, "Caps Opening RTF Command in Braille", braille_formatting_elements_list, current_braille_mode)
        caps_closing_rtf_command_in_braille, braille_formatting_elements_list = get_value_from_braille_json_dictionary_nested_dictionary(braille_json_dictionary_nested_dictionary, "Caps Closing RTF Command in Braille", braille_formatting_elements_list, current_braille_mode)
        bold_opening_rtf_command_in_braille, braille_formatting_elements_list = get_value_from_braille_json_dictionary_nested_dictionary(braille_json_dictionary_nested_dictionary, "Bold Opening RTF Command in Braille", braille_formatting_elements_list, current_braille_mode)
        bold_closing_rtf_command_in_braille, braille_formatting_elements_list = get_value_from_braille_json_dictionary_nested_dictionary(braille_json_dictionary_nested_dictionary, "Bold Closing RTF Command in Braille", braille_formatting_elements_list, current_braille_mode)
        underline_opening_rtf_command_in_braille, braille_formatting_elements_list = get_value_from_braille_json_dictionary_nested_dictionary(braille_json_dictionary_nested_dictionary, "Underline Opening RTF Command in Braille", braille_formatting_elements_list, current_braille_mode)
        underline_closing_rtf_command_in_braille, braille_formatting_elements_list = get_value_from_braille_json_dictionary_nested_dictionary(braille_json_dictionary_nested_dictionary, "Underline Closing RTF Command in Braille", braille_formatting_elements_list, current_braille_mode)
        smallcaps_opening_rtf_command_in_braille, braille_formatting_elements_list = get_value_from_braille_json_dictionary_nested_dictionary(braille_json_dictionary_nested_dictionary, "Smallcaps Opening RTF Command in Braille", braille_formatting_elements_list, current_braille_mode)
        smallcaps_closing_rtf_command_in_braille, braille_formatting_elements_list = get_value_from_braille_json_dictionary_nested_dictionary(braille_json_dictionary_nested_dictionary, "Smallcaps Closing RTF Command in Braille", braille_formatting_elements_list, current_braille_mode)
        line_break_rtf_command_in_braille, braille_formatting_elements_list = get_value_from_braille_json_dictionary_nested_dictionary(braille_json_dictionary_nested_dictionary, "Line Break RTF Command in Braille", braille_formatting_elements_list, current_braille_mode)
        paragraph_break_rtf_command_in_braille, braille_formatting_elements_list = get_value_from_braille_json_dictionary_nested_dictionary(braille_json_dictionary_nested_dictionary, "Paragraph Break RTF Command in Braille", braille_formatting_elements_list, current_braille_mode)
        page_break_rtf_command_in_braille, braille_formatting_elements_list = get_value_from_braille_json_dictionary_nested_dictionary(braille_json_dictionary_nested_dictionary, "Page Break RTF Command in Braille", braille_formatting_elements_list, current_braille_mode)
        section_break_rtf_command_in_braille, braille_formatting_elements_list = get_value_from_braille_json_dictionary_nested_dictionary(braille_json_dictionary_nested_dictionary, "Section Break RTF Command in Braille", braille_formatting_elements_list, current_braille_mode)
        subscript_rtf_command_in_braille, braille_formatting_elements_list = get_value_from_braille_json_dictionary_nested_dictionary(braille_json_dictionary_nested_dictionary, "Subscript RTF Command in Braille", braille_formatting_elements_list, current_braille_mode)
        superscript_rtf_command_in_braille, braille_formatting_elements_list = get_value_from_braille_json_dictionary_nested_dictionary(braille_json_dictionary_nested_dictionary, "Superscript RTF Command in Braille", braille_formatting_elements_list, current_braille_mode)
        tab_rtf_command_in_braille, braille_formatting_elements_list = get_value_from_braille_json_dictionary_nested_dictionary(braille_json_dictionary_nested_dictionary, "Tab RTF Command in Braille", braille_formatting_elements_list, current_braille_mode)
        left_alignment_rtf_command_in_braille, braille_formatting_elements_list = get_value_from_braille_json_dictionary_nested_dictionary(braille_json_dictionary_nested_dictionary, "Left Alignment RTF Command in Braille", braille_formatting_elements_list, current_braille_mode)
        right_alignement_rtf_command_in_braille, braille_formatting_elements_list = get_value_from_braille_json_dictionary_nested_dictionary(braille_json_dictionary_nested_dictionary, "Right Alignment RTF Command in Braille", braille_formatting_elements_list, current_braille_mode)
        centered_alignment_rtf_command_in_braille, braille_formatting_elements_list = get_value_from_braille_json_dictionary_nested_dictionary(braille_json_dictionary_nested_dictionary, "Centered Alignment RTF Command in Braille", braille_formatting_elements_list, current_braille_mode)
        justified_alignment_rtf_command_in_braille, braille_formatting_elements_list = get_value_from_braille_json_dictionary_nested_dictionary(braille_json_dictionary_nested_dictionary, "Justified Alignment RTF Command in Braille", braille_formatting_elements_list, current_braille_mode)
        do_not_split_this_paragraph_rtf_command_in_braille, braille_formatting_elements_list = get_value_from_braille_json_dictionary_nested_dictionary(braille_json_dictionary_nested_dictionary, "Do Not Split This Paragraph RTF Command in Braille", braille_formatting_elements_list, current_braille_mode)
    
    #The function "check_braille_formatting_elements_list_for_ambiguities()" will check if 
    #some values within "braille_formatting_elements_list" are found within other elements 
    #in this list, which could lead to to substitutions within RTF commands. It will provide 
    #all of the pairs of ambiguous formatting elements to the user so that they could fix 
    #the Braille JSON file.
    check_braille_formatting_elements_list_for_ambiguities(braille_formatting_elements_list, current_braille_mode)
    
    #The Braille character list is extracted from the nested JSON dictionary
    #and then sorted in decreasing order of the Braille string length. This way,
    #longer sequences of Braille characters will be processed before shorter ones,
    #thus avoiding issues such as ["⠶", r"'"] being processed before ["⠶⠶", '"'].
    braille_character_list = braille_json_dictionary_nested_dictionary["Character List"]
    braille_character_list.sort(key=lambda x:len(x[0]), reverse = True)
    
    #When checking for duplicate Braille character labels, the formatting elements such 
    #as the opening and closing bold typeform indicators also need to be included, which 
    #are stored in the list "braille_formatting_elements_list".
    braille_character_list_including_formatting_elements = [element[0] for element in braille_character_list] + braille_formatting_elements_list
    
    #The set of duplicate character labels is obtained by casting the list 
    #from the list comprehension that checks every element of 
    #"braille_character_list_including_formatting_elements" for 
    #elements of which the count exceeds one to a set.
    duplicate_braille_character_labels = set([element for element in braille_character_list_including_formatting_elements if braille_character_list_including_formatting_elements.count(element) > 1])
    
    if duplicate_braille_character_labels:
        #The function "get_terminal_dimensions()" will return the number of columns 
        #and rows in the console, to allow to properly format the text and dividers.
        columns, lines = get_terminal_dimensions()

        duplicate_braille_character_labels_string = "\n" + textwrap.fill(f"The following Braille character labels are present in duplicate in the '{current_braille_mode + ".json"}' JSON file. Please correct these ambiguities in the JSON file and launch the application again.", width=columns) + "\n"
        print(duplicate_braille_character_labels_string)

        for duplicate_braille_character_label in duplicate_braille_character_labels:
            print(f"'{duplicate_braille_character_label}'")
    
        input(press_any_key_string)
        sys.exit(1) 
    
    #A placeholder string "P" is added at the beginning and end of the 
    #"complete_transcribed_string" because the code needs to slice the 
    #remaining string after typeform indicators. The placeholders will 
    #be removed after calling the "transcribe_grade_I_braille()" or 
    #transcribe_grade_I_braille_coding_mode()" functions.
    placeholder_string = "P"
    complete_string_of_braille_characters = placeholder_string + complete_string_of_braille_characters + placeholder_string
    
    #The typos designated by the Braille characters "typos_braille_designator" 
    #are replaced with empty strings to remove them.
    complete_string_of_braille_characters = re.sub(typos_braille_designator, "", complete_string_of_braille_characters)
    
    #A different function is called is used when in coding Braille mode,
    #as there is no need to deal with typeform indicators with code files.
    if current_braille_mode == coding_braille_mode_string:
        complete_transcribed_string = transcribe_grade_I_braille_coding_mode(
            uppercase_prefix_braille_character,
            decimal_point_braille_character_list,
            numeric_fraction_line_braille_character_list,
            new_line_braille_character, 
            tab_braille_character,
            number_of_spaces_for_tabs,
            braille_character_list,
            complete_string_of_braille_characters,
            current_braille_mode
        )
    #This "else" statement will run when the Grade I Braille Mode 
    #or the Extended Grade I Braille Mode are selected.
    else:
        #The "transcribe_grade_I_braille()" function will transcribe the 
        #Braille characters into printed form and return the corresponding 
        #string.
        complete_transcribed_string = transcribe_grade_I_braille(
            uppercase_prefix_braille_character,
            decimal_point_braille_character_list,
            thousandths_separator_braille_character_list,
            numeric_fraction_line_braille_character_list,
            braille_character_list,
            complete_string_of_braille_characters,
            language_string_lowercased,
            ocr_output_file_format,
            rtf_prolog_text,
            italics_opening_rtf_command_in_braille,
            italics_closing_rtf_command_in_braille,
            caps_opening_rtf_command_in_braille,
            caps_closing_rtf_command_in_braille,
            bold_opening_rtf_command_in_braille,
            bold_closing_rtf_command_in_braille,
            underline_opening_rtf_command_in_braille,
            underline_closing_rtf_command_in_braille,
            smallcaps_opening_rtf_command_in_braille,
            smallcaps_closing_rtf_command_in_braille,
            line_break_rtf_command_in_braille,
            paragraph_break_rtf_command_in_braille,
            page_break_rtf_command_in_braille,
            section_break_rtf_command_in_braille,
            subscript_rtf_command_in_braille,
            superscript_rtf_command_in_braille,
            tab_rtf_command_in_braille,
            left_alignment_rtf_command_in_braille,
            right_alignement_rtf_command_in_braille,
            centered_alignment_rtf_command_in_braille,
            justified_alignment_rtf_command_in_braille,
            do_not_split_this_paragraph_rtf_command_in_braille,
            current_braille_mode
        )  
    
    #A placeholder string "P" is added at the beginning and end of the 
    #"complete_transcribed_string" because the code needs to slice the 
    #remaining string after typeform indicators. The placeholders will 
    #be removed after calling the "transcribe_grade_I_braille()" or 
    #transcribe_grade_I_braille_coding_mode()" functions.
    complete_transcribed_string = complete_transcribed_string[1:-1]

    #Spaces (if present) are then removed before closing parentheses,
    #question marks, exclamation marks, commas, colons, semicolons and RTF escapes
    #for closing double (\'94) or single (\'92) quotes, as there should typically
    #not be any spaces before these characters in English text.    
    if language_string_lowercased == "english" and current_braille_mode != coding_braille_mode_string:
        (complete_transcribed_string.replace(" .", ".").replace(" ,", ",").replace(" :", ":")
        .replace(" ;", ";").replace("( ", "(").replace(" )", ")").replace(" ?", "?")
        .replace(" !", "!").replace("\\'93 ", "\\'93").replace("\\'91 ", "\\'91")
        .replace(" \\'94", "\\'94").replace(" \\'92", "\\'92"))
 
    #The value of "ocr_output_file_format" is lowercased for use as a file extension, 
    #any periods are removed, as a period will be added when writing the document file
    #and any residual spaces are stripped out.    
    ocr_output_file_format = ocr_output_file_format.lower().replace(".", "").strip()
    
    if ocr_output_file_format == "rtf":
        #The RTF escapes are substituted for the symbols to allow for adequate representation within
        #the RTF file.
        rtf_escapes = [['…', r"\'85"], ['†', r"\'86"], ['‡', r"\'87"],  ['✕', r"\'d7"], ['×', r"\'d7"], 
        [r"\+", r"\'2b"], ['⋅', r"\'b7"], ['·', r"\'b7"], ['÷', r"\'f7"], ['/', r"\'2f"], ['>', r"\'3e"], 
        ['<', r"\'3c"], ['¢', r"\'a2"], [r"\$", r"\'24"], ['¤', r"\'A4"], ['¥', r"\'a5"],  [r'\[', r"\'5b"],
        [r"\]", r"\'5d"], [r"\^", r"\'5e"], ['‸', r"\'5e"], ['ˆ', r"\'88"], ['`', r"\'60"], ['´', r"\'b4"], 
        ['”', r"\'94"], [r"\|", r"\'7c"], ['¦', r"\'a6"], ['£', r"\'a3"], ['″', r"\'22"], ['%', r"\'25"], 
        ['‰', r"\'89"], ['Š', r"\'8a"], ['š', r"\'9a"], ['‹', r"\'8b"], ['›', r"\'9b"], ['Œ', r"\'8c"], 
        ['œ', r"\'9c"], ['Ÿ', r"\'9f"], ['Ž', r"\'8e"], ['ž', r"\'9e"], ['°', r"\'b0"], ['#', r"\'23"], 
        ['&', r"\'26"], ['©', r"\'a9"], ['™', r"\'99"], ['•', r"\'95"], ['@', r"\'40"], [r'\*', r"\'2a"], 
        ['~', r"\'98"], ['∼', r"\'98"], ['±', r"\'b1"], ['€', r"\'80"], ['ƒ', r"\'83"], ['‚', r"\'82"], 
        ['„', r"\'84"], ['¶', r"\'b6"], ['®', r"\'ae"], ['§', r"\'a7"], ['«', r"\'ab"], ['»', r"\'bb"], 
        ['¡', r"\'a1"], ['¿', r"\'bf"], ['¨', r"\'a8"], ['ª', r"\'aa"], ['º', r"\'ba"], ['¬', r"\'ac"], 
        ['¯', r"\'af"], ['ˉ', r"\'af"], ['¼', r"\'bc"], ['½', r"\'bd"], ['¾', r"\'be"], ['¹', r"\'b9"], 
        ['²', r"\'b2"], ['³', r"\'b3"], ['µ', r"\'b5"], ['¸', r"\'b8"], ['À', r"\'c0"], ['Á', r"\'c1"], 
        ['Â', r"\'c2"], ['Ã', r"\'c3"], ['Ä', r"\'c4"], ['Å', r"\'c5"], ['Æ', r"\'c6"], ['Ç', r"\'c7"], 
        ['È', r"\'c8"], ['É', r"\'c9"], ['Ê', r"\'ca"], ['Ë', r"\'cb"], ['Ì', r"\'cc"], ['Í', r"\'cd"], 
        ['Î', r"\'ce"], ['Ï', r"\'cf"], ['Ð', r"\'d0"], ['Ñ', r"\'d1"], ['Ò', r"\'d2"], ['Ó', r"\'d3"], 
        ['Ô', r"\'d4"], ['Õ', r"\'d5"], ['Ö', r"\'d6"], ['Ø', r"\'d8"], ['Ù', r"\'d9"], ['Ú', r"\'da"], 
        ['Û', r"\'db"], ['Ü', r"\'dc"], ['Ý', r"\'dd"], ['Þ', r"\'de"], ['ß', r"\'df"], ['à', r"\'e0"], 
        ['á', r"\'e1"], ['â', r"\'e2"], ['ã', r"\'e3"], ['ä', r"\'e4"], ['å', r"\'e5"], ['æ', r"\'e6"], 
        ['ç', r"\'e7"], ['è', r"\'e8"], ['é', r"\'e9"], ['ê', r"\'ea"], ['ë', r"\'eb"], ['ì', r"\'ec"], 
        ['í', r"\'ed"], ['î', r"\'ee"], ['ï', r"\'ef"], ['ð', r"\'f0"], ['ñ', r"\'f1"], ['ò', r"\'f2"], 
        ['ó', r"\'f3"], ['ô', r"\'f4"], ['õ', r"\'f5"], ['ö', r"\'f6"], ['ø', r"\'f8"], ['ù', r"\'f9"], 
        ['ú', r"\'fa"], ['û', r"\'fb"], ['ü', r"\'fc"], ['ý', r"\'fd"], ['þ', r"\'fe"], ['ÿ', r"\'ff"], 
        [r"\-", r"\'2d"], ["—", r"\'97"], ['–', r"\'96"], ['_', r"\'5f"], ["‘", r"\'91"], ["’", r"\'92"], 
        ['“', r"\'93"], ['=', r"\'3d"]]
        for escape in rtf_escapes:
            complete_transcribed_string = re.sub(escape[0], escape[1], complete_transcribed_string)
        #If the output file format is RTF, then the "complete_transcribed_string" is 
        #prefaced with the prolog string and suffixed with a closing curly bracket. 
        complete_transcribed_string = rtf_prolog_text + complete_transcribed_string + "}"

    #These changes apply to the TXT files, which may have RTF commands in them,
    #and must not be made when the coding mode is enabled, as there shouldn't be 
    #any RTF commands in there, and we do not want to remove spaces that were 
    #substituted for "\tab" RTF commands in code files.
    if current_braille_mode != coding_braille_mode_string:
        #Perform a series of string substitutions on "complete_transcribed_string"
        #to yield the final text. The following line replaces replaces "\par" with "\par\pard ",
        #to set the new paragraph's formatting to the default settings. 
        #An extra space is included after every RTF command, in case the user forgot to include
        #the optional space after RTF commands, which would "eat up" a regular space. Any spaces
        #in excess of two are automatically filtered out right after.
        complete_transcribed_string = (complete_transcribed_string.replace(r"\par", r"\par\pard ")
        .replace(r"\ql", r"\ql ").replace(r"\qr", r"\qr ").replace(r"\qj", r"\qj ")
        .replace(r"\qc", r"\qc ").replace(r"\b0", r"\b0 ").replace(r"\i0", r"\i0 ")
        .replace(r"\scaps0", r"\scaps0 ").replace(r"\strike0", r"\strike0 ").replace(r"\ul0", r"\ul0 ")
        .replace(r"\sub", r"\sub ").replace(r"\super", r"\super ").replace(r"\keepn", r"\keepn "))
        
        #Sequences of two or more successive spaces will be changed for a single space.
        complete_transcribed_string = re.sub(r"[' ']{2,}", " ", complete_transcribed_string)

        #Any spaces before a line, paragraph, page or section break will be 
        #removed, as you do not want any residual spaces before these.
        for break_pattern in [r"\\line", r"\\par\\pard", r"\\page", r"\\sbkpage"]:
            complete_transcribed_string = re.sub(r"[ ]*(" + break_pattern + r")", r"\1", complete_transcribed_string)

    #If a file name was extracted from the first JPEG Braille scan,
    #then it will be used to name the output file. Otherwise,
    #the "OCR Text Document" will be used instead.
    if OCR_text_file_name:
        ocr_output_file_name = f"{OCR_text_file_name}.{ocr_output_file_format}" 
    else:
        ocr_output_file_name = f"OCR Text Document.{ocr_output_file_format}"
    
    with open(ocr_output_file_name, "w", encoding="utf-8") as f:
        f.write(complete_transcribed_string)
    
    #The function "get_terminal_dimensions()" will return the number of columns 
    #and rows in the console, to allow to properly format the text and dividers.
    columns, lines = get_terminal_dimensions()

    print("\n" + textwrap.fill(f"Successfully generated your document '{ocr_output_file_name}' in the 'BrailleReader' folder.", width = columns))

    input(press_any_key_string)
    
    return json_settings_dictionary
  
  
#The function "get_user_settings()" will retrieve the current settings from the 
#"json_settings_dictionary" and store them into some variables that will be returned.
#If any of these values are invalid, the default setting found in the dictionary 
#"json_default_settings_dictionary" will be used instead.
def get_user_settings(json_settings_dictionary, json_default_settings_dictionary):    

    scan_dpi = json_settings_dictionary["Scan Resolution in DPI"]
    #Reset dpi to the default value of 200 if 
    #the JSON data is invalid or under 100.
    if not (is_valid_positive_int_or_float(scan_dpi) and scan_dpi >= 100):
        scan_dpi = int(json_default_settings_dictionary["Scan Resolution in DPI"])
    #Otherwise its value will be casted to an integer in case it was a float value.
    else:
        scan_dpi = int(scan_dpi)

    brightness_level = json_settings_dictionary["Brightness Level"]
    #Reset brightness level to the default value of 0 
    #(no changes) if the JSON data is invalid. The value 
    #will be casted to an integer in case it was a float value.
    if not is_valid_int_or_float(brightness_level):
        brightness_level = int(json_default_settings_dictionary["Brightness Level"])
    #Otherwise its value will be casted to an integer in case it was a float value.
    else:
        brightness_level = int(brightness_level)

    contrast_level = json_settings_dictionary["Contrast Level"]
    #Reset contrast level to the default value of 1.0 
    #(no changes) if the JSON data is invalid or negative. 
    if not (is_valid_positive_int_or_float(contrast_level)):
        contrast_level = float(json_default_settings_dictionary["Contrast Level"])
    #Otherwise its value will be casted to an float in case it was a integer value.
    else:
        contrast_level = float(contrast_level)

    paper_color_filter_threshold = json_settings_dictionary["Paper Color Filter Threshold"]
    #Reset paper color threshold level to the default value of 255 
    #(no changes) if the JSON data is invalid or negative. The value 
    #will be casted to an integer in case it was a float value.
    if not (is_valid_positive_int_or_float(paper_color_filter_threshold)):
        paper_color_filter_threshold = int(json_default_settings_dictionary["Paper Color Filter Threshold"])
    #Otherwise its value will be casted to an integer in case it was a float value.
    else:
        paper_color_filter_threshold = int(paper_color_filter_threshold)

    current_US_Letter_or_A4_format_string = json_settings_dictionary["A4 or US Letter Format Selection"]
    #If the lowercased and stripped value of 
    #"current_US_Letter_or_A4_format_string"
    #isn't in the list '["us letter", "a4"]',
    #then its value will be set to "US Letter".
    if current_US_Letter_or_A4_format_string.lower().strip() not in ["us letter", "a4"]:
        current_US_Letter_or_A4_format_string = json_default_settings_dictionary["A4 or US Letter Format Selection"]

    braille_cell_line_pixel_width = json_settings_dictionary["Braille Cell Line Pixel Width"]
    #If the value of "braille_cell_line_pixel_width" is invalid, or lesser than or 
    #equal to zero, then the default value of 3 px will be used instead. 
    #The value will be casted to an integer in case it was a float value.
    if not is_valid_positive_non_zero_int_or_float(braille_cell_line_pixel_width):
        braille_cell_line_pixel_width = int(json_default_settings_dictionary["Braille Cell Line Pixel Width"])
    #Otherwise its value will be casted to an integer in case it was a float value.
    else:
        braille_cell_line_pixel_width = int(braille_cell_line_pixel_width)

    braille_cell_line_color_rgb_tuple_string = json_settings_dictionary["Braille Cell Line RGB or Hex Code Color"].lower().strip()
    #The search pattern is comprised of "rgb(", followed by one to three digits, a comma,
    #the presence of zero or one space, a sequence of one to three digits, a comma, the 
    #presence of zero or one space and a final series of one to three digits, followed 
    #by a closing parenthesis.
    rgb_tuple_string_search_hits = re.findall(r"rgb[(]\d{1,3},[ ]?\d{1,3},[ ]?\d{1,3}[)]", 
        braille_cell_line_color_rgb_tuple_string)
    #If the value of "braille_cell_line_color_rgb_tuple_string" wasn't 
    #a properly formatted rgb tuple string (e.g., "rgb(0, 0, 0)"),
    #then the default value of "rgb(200, 200, 200)" will be used 
    #instead.
    if not rgb_tuple_string_search_hits:
        braille_cell_line_color_rgb_tuple_string = json_default_settings_dictionary["Braille Cell Line RGB or Hex Code Color"].lower().strip()

    page_numbers_text_color_rgb_tuple_string = json_settings_dictionary["Page Numbers Font RGB or Hex Code Color"].lower().strip()
    #The search pattern is comprised of "rgb(", followed by one to three digits, a comma,
    #the presence of zero or one space, a sequence of one to three digits, a comma, the 
    #presence of zero or one space and a final series of one to three digits, followed 
    #by a closing parenthesis.
    rgb_tuple_string_search_hits = re.findall(r"rgb[(]\d{1,3},[ ]?\d{1,3},[ ]?\d{1,3}[)]", 
        page_numbers_text_color_rgb_tuple_string)
    #If the value of "page_numbers_text_color_rgb_tuple_string" wasn't 
    #a properly formatted rgb tuple string (e.g., "rgb(0, 0, 0)"),
    #then the default value of "rgb(200, 200, 200)" will be used 
    #instead.
    if not rgb_tuple_string_search_hits:
        page_numbers_text_color_rgb_tuple_string = json_default_settings_dictionary["Braille Cell Line RGB or Hex Code Color"].lower().strip()

    number_of_standard_deviations_for_detecting_dots = json_settings_dictionary["Braille Dot Detection Multiplier"]
    #If the value of "number_of_standard_deviations_for_detecting_dots" 
    #is invalid, then the default value will be used instead. 
    if not is_valid_positive_non_zero_int_or_float(number_of_standard_deviations_for_detecting_dots):
        number_of_standard_deviations_for_detecting_dots = float(json_default_settings_dictionary["Braille Dot Detection Multiplier"])
    #Otherwise its value will be casted to a float in case it was an integer value.
    else:
        number_of_standard_deviations_for_detecting_dots = float(number_of_standard_deviations_for_detecting_dots)

    is_auto_collate_mode_on = json_settings_dictionary["Auto Collate Mode"]
    #If the value of "is_auto_collate_mode_on" isn't a Boolean, 
    #then it will be set to its default value of "False".
    if not isinstance(is_auto_collate_mode_on, bool):
        is_auto_collate_mode_on = json_default_settings_dictionary["Auto Collate Mode"]  
    
    #If the value of "current_braille_mode" isn't one of "grade_I_braille_mode_string", 
    #"extended_grade_I_braille_mode_string" or "coding_braille_mode_string", then it will 
    #be reset to its default value.
    current_braille_mode = json_settings_dictionary["Current Braille Mode"]
    if current_braille_mode not in [grade_I_braille_mode_string, extended_grade_I_braille_mode_string, coding_braille_mode_string]:
        json_default_settings_dictionary["Current Braille Mode"]
    
    generate_notebook_pages_in_duplex_mode = json_settings_dictionary["Generate Notebook Pages in Duplex Mode"]
    #If the value of "generate_notebook_pages_in_duplex_mode" isn't a Boolean, 
    #then it will be set to its default value of "False".
    if not isinstance(generate_notebook_pages_in_duplex_mode, bool):
        generate_notebook_pages_in_duplex_mode = json_default_settings_dictionary["Generate Notebook Pages in Duplex Mode"] 
    
    pdf_quality_percentage = json_settings_dictionary["PDF Document JPEG Image Quality Percentage"]
    #If the value of "pdf_quality_percentage" is invalid, or lesser than one, 
    #then the default value will be used instead. 
    #The value will be casted to an integer in case it was a float value.
    if not is_valid_positive_non_zero_int_or_float(pdf_quality_percentage):
        pdf_quality_percentage = int(json_default_settings_dictionary["PDF Document JPEG Image Quality Percentage"])
    #Otherwise its value will be casted to an integer in case it was a float value.
    else:
        pdf_quality_percentage = int(pdf_quality_percentage)
    
    ocr_output_file_format = str(json_settings_dictionary["OCR Output File Format"]).upper()
    if ocr_output_file_format not in ["RTF", "TXT"]:
        ocr_output_file_format = json_default_settings_dictionary["OCR Output File Format"]
    
    number_of_pages = json_settings_dictionary["Total Number of Notebook Pages to Generate"]
    #If the value of "number_of_pages" is invalid, or lesser than one, 
    #then the default value will be used instead. 
    #The value will be casted to an integer in case it was a float value.
    if not is_valid_positive_non_zero_int_or_float(number_of_pages):
        number_of_pages = int(json_default_settings_dictionary["Total Number of Notebook Pages to Generate"])
    #Otherwise its value will be casted to an integer in case it was a float value.
    else:
        number_of_pages = int(number_of_pages)
        
    starting_page_number = json_settings_dictionary["Notebook Starting Page Number"]
    #If the value of "starting_page_number" is invalid, or lesser than one, 
    #then the default value of one will be used instead. 
    #The value will be casted to an integer in case it was a float value.
    if not is_valid_positive_non_zero_int_or_float(starting_page_number):
        starting_page_number = 1
    #Otherwise its value will be casted to an integer in case it was a float value.
    else:
        starting_page_number = int(starting_page_number)
    
    do_write_page_numbers = json_settings_dictionary["Print Page Numbers Mode"]
    #If the value of "do_write_page_numbers" isn't a Boolean, 
    #then it will be set to its default value of "True".
    if not isinstance(do_write_page_numbers, bool):
        do_write_page_numbers = json_default_settings_dictionary["Print Page Numbers Mode"]  
    
    page_numbers_font_size = json_settings_dictionary["Page Numbers Font Size"]
    #If the value of "page_numbers_font_size" is invalid, or lesser than one, 
    #then the default value will be used instead. 
    #The value will be casted to an integer in case it was a float value.
    if not is_valid_positive_non_zero_int_or_float(page_numbers_font_size):
        page_numbers_font_size = int(json_default_settings_dictionary["Page Numbers Font Size"])
    #Otherwise its value will be casted to an integer in case it was a float value.
    #Otherwise its value will be casted to an integer in case it was a float value.
    else:
        page_numbers_font_size = int(page_numbers_font_size)
    
    page_numbers_font = None
    if not os.path.exists(page_numbers_font_path):
        os.makedirs(page_numbers_font_path)
    #The cover True Type Font file (".ttf") is automatically retrieved
    #within the "Cover font TTF file" folder.
    path_ttf = os.path.join(page_numbers_font_path, "*.ttf")
    ttf_files = glob.glob(path_ttf)
    
    if len(ttf_files) >= 1:
        page_numbers_font = ImageFont.truetype(ttf_files[0], page_numbers_font_size)
    
    #If the lowercased and stripped value of 
    #"current_US_Letter_or_A4_format_string" 
    #is equal to "a4", then the value of 
    #"is_A4_format_selected" will be set 
    #to "True" and the template pixel 
    #dimensions will be set to those of 
    #an A4 page at 300 dpi.    
    if current_US_Letter_or_A4_format_string.lower().strip() == "a4":
        is_A4_format_selected = True
        template_pixel_width_at_300_dpi = 2480
        template_pixel_height_at_300_dpi = 3508   
    #Otherwise, the value of "current_US_Letter_or_A4_format_string"
    #will be set to "US Letter" (in case it didn't correspond to 
    #A4 nor US Letter), the value of "is_A4_format_selected"
    #will be set to "False" and the template pixel dimensions 
    #will be set to those of a US Letter page at 300 dpi.
    else:
        current_US_Letter_or_A4_format_string = "US Letter"
        is_A4_format_selected = False
        template_pixel_width_at_300_dpi = 2550
        template_pixel_height_at_300_dpi = 3300

    #The variable "scan_dpi_correction_factor" will hold the 
    #correction factor to deal with cases where the pages 
    #were scanned at a resolution other than 300 dpi, as 
    #all of the pixel measurements in the template were 
    #done at 300 dpi. It is calculated by dividing the 
    #user's scanning resolution in dpi by the default 
    #300.
    scan_dpi_correction_factor = scan_dpi/300

    #The variable "bottom_y_coordinate_for_scanning_for_black_squares" will hold 
    #the bottom "y" coordinate representing the lower boundary where the black 
    #squares will be screened for in the scans. Setting this value to a higher 
    #pixel value will allow more flexibility when detecting the black squares 
    #on scans of pages that were scaled down while printing, resulting in the 
    #black squares to be pushed down on the page. 
    bottom_y_coordinate_for_scanning_for_black_squares = round(
        275  * scan_dpi_correction_factor)

    return (
        scan_dpi,
        brightness_level,
        contrast_level,
        paper_color_filter_threshold,
        current_US_Letter_or_A4_format_string,
        braille_cell_line_pixel_width,
        braille_cell_line_color_rgb_tuple_string,
        page_numbers_text_color_rgb_tuple_string,
        number_of_standard_deviations_for_detecting_dots,
        generate_notebook_pages_in_duplex_mode,
        number_of_pages,
        starting_page_number,
        do_write_page_numbers,
        page_numbers_font_size,
        page_numbers_font,
        is_A4_format_selected,
        template_pixel_width_at_300_dpi,
        template_pixel_height_at_300_dpi,
        scan_dpi_correction_factor,
        bottom_y_coordinate_for_scanning_for_black_squares,
        pdf_quality_percentage,
        ocr_output_file_format,
        is_auto_collate_mode_on,
        current_braille_mode
    )

#The "get_black_square_measurements_in_template()" function will calculate various 
#coordinates and distances pertaining to the black squares in the template at 
#300 dpi and return them.
def get_black_square_measurements_in_template(template_pixel_width_at_300_dpi, ):
    #The top "y" coordinate of the left black square in the template is set to the
    #value of the quarter inch margin in pixels (at 300 dpi, this means 75 pixels).  
    top_y_black_squares_in_template = quarter_inch_margin_pixels_at_300_dpi
    bottom_y_black_squares_in_template = (quarter_inch_margin_pixels_at_300_dpi + 
        black_square_side_dimension_in_template)
    #The top "y" coordinate of the first row of Braille cells in the 
    #grid pages is set to the equivalent of one inch below the top of 
    #the pages (300 pixels at 300 dpi)
    grid_top_y_in_template = one_inch_in_pixels_at_300_dpi
    #The horizontal distance between the center of the two black squares is 
    #calculated by subtracting the total horizontal margin of 300 pixels and the width 
    #of one black square (as we are measuring from the center of the squares, thereby 
    #excluding the outer halves of the squares) from the width of the canvas.
    horizontal_pixel_distance_between_center_of_the_black_squares_template = (
        template_pixel_width_at_300_dpi - one_inch_in_pixels_at_300_dpi - 
        black_square_side_dimension_in_template)
    #The center "y" coordinate of the black squares on the template is calculated by 
    #adding half the black square side dimension to the top "y" coordinate of the 
    #black squares.
    black_squares_center_y_template = top_y_black_squares_in_template + black_square_side_dimension_in_template/2
    #The vertical pixel distance between the center "y" coordinate of the black squares 
    #and the top of the Braille cell grid is calculated by subtracting the center "y" coordinate 
    #of the black squares ("black_squares_center_y_template") from the grid top "y" 
    #coordinate ("grid_top_y_in_template").
    vertical_pixel_distance_between_center_of_the_black_squares_and_top_of_grid_template = (
        grid_top_y_in_template - black_squares_center_y_template)
        
    return (
        top_y_black_squares_in_template,
        bottom_y_black_squares_in_template,
        grid_top_y_in_template,
        horizontal_pixel_distance_between_center_of_the_black_squares_template,
        black_squares_center_y_template,
        vertical_pixel_distance_between_center_of_the_black_squares_and_top_of_grid_template
        )     
  
#The function "get_number_of_braille_cells_in_grid_width_and_height()" will return 
#the number of Braille cells in each row of the grid, and the number of Braille cells 
#in each column of the grid, which depends on whether the pages were printed in US Letter 
#or A4 format.
def get_number_of_braille_cells_in_grid_width_and_height(is_A4_format_selected):
    if is_A4_format_selected:
        number_of_braille_cells_per_grid_row = 35
        number_of_braille_cells_per_grid_column = 30
    else:
        number_of_braille_cells_per_grid_row = 36
        number_of_braille_cells_per_grid_column = 28
    
    return number_of_braille_cells_per_grid_row, number_of_braille_cells_per_grid_column
  
#The function "generate_notebook_page()" will 
#generate a notebook page and save it as a PDF 
#file, or append it to an existing PDF file.
def generate_notebook_page(
    scan_dpi,
    brightness_level,
    contrast_level,
    paper_color_filter_threshold,
    current_US_Letter_or_A4_format_string,
    braille_cell_line_pixel_width,
    braille_cell_line_color_rgb_tuple_string,
    page_numbers_text_color_rgb_tuple_string,
    generate_notebook_pages_in_duplex_mode,
    current_page_index,
    starting_page_number,
    do_write_page_numbers,
    page_numbers_font_size,
    page_numbers_font,
    is_A4_format_selected,
    template_pixel_width_at_300_dpi,
    template_pixel_height_at_300_dpi,
    scan_dpi_correction_factor,
    bottom_y_coordinate_for_scanning_for_black_squares,
    pdf_quality_percentage):

    #===================================================================================
    #GENERATING CANVAS
    #===================================================================================
    grid_template = Image.new(mode="RGB", 
        size=(template_pixel_width_at_300_dpi, template_pixel_height_at_300_dpi),
        color="rgb(255, 255, 255)")

    grid_template_editable = ImageDraw.Draw(grid_template)

    #===================================================================================
    #DRAWING TEMPLATE GRID
    #===================================================================================        
    
    #The function "get_number_of_braille_cells_in_grid_width_and_height()" will return 
    #the number of Braille cells in each row of the grid, and the number of Braille cells 
    #in each column of the grid, which depends on whether the pages were printed in US Letter 
    #or A4 format.
    number_of_braille_cells_per_grid_row, number_of_braille_cells_per_grid_column = get_number_of_braille_cells_in_grid_width_and_height(is_A4_format_selected)
    
    #If the notebook pages are meant to be printed in simplex mode 
    #("generate_notebook_pages_in_duplex_mode == False"), or if they 
    #will be printed in duplex mode and the current page index is 
    #even, meaning that it is a right-hand page (since the first page 
    #at the index zero is a right-hand page), then the gutter margin 
    #of three quarter inch will be located on the left-hand side 
    #of the page.
    if (not generate_notebook_pages_in_duplex_mode or 
        generate_notebook_pages_in_duplex_mode and current_page_index%2 == 0):
        #===================================================================================
        #TEMPLATE DIMENSIONS CALCULATION
        #===================================================================================    
        #The left "x" coordinate of the left black square in the template is set to the 
        #value of the quarter inch margin in pixels (at 300 dpi, this means 75 pixels).
        left_x_left_black_square_in_template = gutter_margin_pixels_at_300_dpi
        #The right "x" coordinate of the left black square in the template is set to the 
        #sum of the left "x" coordinate of the black square, plus the black square dimension 
        #in pixels in the template.
        right_x_left_black_square_in_template = (left_x_left_black_square_in_template + 
            black_square_side_dimension_in_template)
        #The left "x" coordinate of the right black square in the template is calculated 
        #by subtracting the quarter inch margins in pixels (at 300 dpi) and the black 
        #square dimension in pixels in the template from the total width of the canvas 
        #at 300 dpi.
        left_x_right_black_square_in_template = (template_pixel_width_at_300_dpi - 
            quarter_inch_margin_pixels_at_300_dpi - black_square_side_dimension_in_template)
        #The right "x" coordinate of the right black square in the template is set to the 
        #sum of the left "x" coordinate of the black square, plus the black square dimension 
        #in pixels in the template.
        right_x_right_black_square_in_template = (left_x_right_black_square_in_template + 
            black_square_side_dimension_in_template)
    #If the notebook pages are meant to be printed in duplex mode 
    #and the current page index is odd-numbered, meaning that it 
    #is a left-hand page (since the first page at the index zero 
    #is a right-hand page), then the gutter margin of three quarter 
    #inch will be located on the right-hand side of the page.
    elif generate_notebook_pages_in_duplex_mode:
        if current_page_index%2 != 0:
            #===================================================================================
            #TEMPLATE DIMENSIONS CALCULATION
            #===================================================================================    
            #The left "x" coordinate of the left black square in the template is set to the 
            #value of the quarter inch margin in pixels (at 300 dpi, this means 75 pixels).
            left_x_left_black_square_in_template = quarter_inch_margin_pixels_at_300_dpi
            #The right "x" coordinate of the left black square in the template is set to the 
            #sum of the left "x" coordinate of the black square, plus the black square dimension 
            #in pixels in the template.
            right_x_left_black_square_in_template =  (left_x_left_black_square_in_template + 
                black_square_side_dimension_in_template)
            #The left "x" coordinate of the right black square in the template is calculated 
            #by subtracting the gutter margin in pixels (at 300 dpi) and the black 
            #square dimension in pixels in the template from the total width of the canvas 
            #at 300 dpi.
            left_x_right_black_square_in_template = (template_pixel_width_at_300_dpi - 
                gutter_margin_pixels_at_300_dpi - black_square_side_dimension_in_template)
            #The right "x" coordinate of the right black square in the template is set to the 
            #sum of the left "x" coordinate of the black square, plus the black square dimension 
            #in pixels in the template.
            right_x_right_black_square_in_template = (left_x_right_black_square_in_template + 
                black_square_side_dimension_in_template)
    
    #The "get_black_square_measurements_in_template()" function will calculate various 
    #coordinates and distances pertaining to the black squares in the template at 
    #300 dpi and return them.
    (top_y_black_squares_in_template,
    bottom_y_black_squares_in_template,
    grid_top_y_in_template,
    horizontal_pixel_distance_between_center_of_the_black_squares_template,
    black_squares_center_y_template,
    vertical_pixel_distance_between_center_of_the_black_squares_and_top_of_grid_template
    ) = get_black_square_measurements_in_template(template_pixel_width_at_300_dpi)

    #The left "x" coordinate of the first cell in the Braille cell grid is set to 
    #the value of "left_x_left_black_square_in_template", which is itself 
    #equal to the quarter inch margins in the template (at 300 dpi, this is 75 px).
    grid_left_x_in_template = left_x_left_black_square_in_template
    
    current_braille_cell_left_x = grid_left_x_in_template
    current_braille_cell_top_y = grid_top_y_in_template
    
    for i in range(number_of_braille_cells_per_grid_column):
        for j in range(number_of_braille_cells_per_grid_row):
            #The variable "horizontal_line_y" will hold the "y" coordinates of the two horizontal 
            #lines that will be drawn in the Braille cells. With each iteration of the "for k in range(2):"
            #loop, its value will be adjusted such that it moves down (k+1) times the Braille subcell's 
            #square side dimension ("braille_cell_inner_square_dimension") from the top of the Braille cell.                
            for k in range(2):
                horizontal_line_y = current_braille_cell_top_y + (k + 1) * braille_cell_inner_square_dimension
                
                grid_template_editable.line([(current_braille_cell_left_x, horizontal_line_y),
                (current_braille_cell_left_x + braille_cell_width, horizontal_line_y)], 
                fill=braille_cell_line_color_rgb_tuple_string,
                width=braille_cell_line_pixel_width)

            #The variable "vertical_line_x" will hold the "x" coordinate of the vertical 
            #line that will be drawn in the middle of the Braille cells. Its value is 
            #calculated by adding the Braille subcell's square side dimension 
            #("braille_cell_inner_square_dimension") to the left "x" coordinate 
            #of the Braille cell.
            vertical_line_x = current_braille_cell_left_x + braille_cell_inner_square_dimension
            
            grid_template_editable.line([(vertical_line_x, current_braille_cell_top_y),
            (vertical_line_x, current_braille_cell_top_y + braille_cell_height)], 
            fill=braille_cell_line_color_rgb_tuple_string,
            width=braille_cell_line_pixel_width)
            
            #Black squares are drawn in the top corners of the page, for the segmentation
            #code to be able to align the pages accurately. As such, the outer vertical 
            #edges of the corner squares line up with the center "x" coordinate of the 
            #first and last vertical lines of the grid.
            grid_template_editable.rectangle([(current_braille_cell_left_x, current_braille_cell_top_y),
                (current_braille_cell_left_x + braille_cell_width, current_braille_cell_top_y + braille_cell_height)], 
                outline=braille_cell_line_color_rgb_tuple_string,
                width=braille_cell_line_pixel_width)
                
            #Moving on to the next cell on the same row, so we increment the value of 
            #"current_braille_cell_left_x" by the width of the Braille cells, plus the 
            #horizontal spacer between Braille cells.
            current_braille_cell_left_x += braille_cell_width + horizontal_spacer_between_braille_cells
        
        #Upon finishing to draw a row of Braille cells, the value of "current_braille_cell_left_x"
        #is reset to the left "x" coordinate of the grid of Braille cells and the value of 
        #"current_braille_cell_top_y" is incremented by the height of the Braille cells plus
        #the vertical spacer between Braille cells.
        current_braille_cell_left_x = grid_left_x_in_template
        current_braille_cell_top_y += braille_cell_height + vertical_spacer_between_braille_cells

    #===================================================================================
    #DRAWING TEMPLATE BLACK SQUARES
    #===================================================================================
    #Black squares are drawn in the top corners of the page, for the segmentation
    #code to be able to align the pages accurately. As such, the outer vertical 
    #edges of the corner squares line up with the center "x" coordinate of the 
    #first and last vertical lines of the grid.
    grid_template_editable.rectangle([(left_x_left_black_square_in_template, top_y_black_squares_in_template),
    (right_x_left_black_square_in_template, bottom_y_black_squares_in_template)], fill="Black")

    grid_template_editable.rectangle([(left_x_right_black_square_in_template, top_y_black_squares_in_template), 
    (right_x_right_black_square_in_template, bottom_y_black_squares_in_template)], fill="Black")
     
    #===================================================================================
    #DRAWING PAGE NUMBER
    #===================================================================================
    
    #The page number's middle "y" coordinate is calculated by adding half the difference 
    #between the page height and the current value of "current_braille_cell_top_y", 
    #minus the 25 pixels that were added after the bottom of the last cell to the 
    #current value of "current_braille_cell_top_y".
    page_number_middle_y = (round(current_braille_cell_top_y - vertical_spacer_between_braille_cells + 
        (template_pixel_height_at_300_dpi - current_braille_cell_top_y)/2))
    
    #If the current page index is odd-numbered, then it means that it
    #is a right-hand page, as the first page at index zero is a right-hand
    #page. The page number will then be written in the lower right corner 
    #of the page. Also, if the pages are meant to be printed in simplex 
    #mode, then they will all be right-hand pages with page numbers in 
    #the lower right corners.
    if do_write_page_numbers and (not generate_notebook_pages_in_duplex_mode or current_page_index%2 == 0):
        
        page_number_outer_margin_x = template_pixel_width_at_300_dpi - quarter_inch_margin_pixels_at_300_dpi
        
        grid_template_editable.text((page_number_outer_margin_x, page_number_middle_y),
        str(starting_page_number + current_page_index), fill=page_numbers_text_color_rgb_tuple_string, 
        font=page_numbers_font, font_size=page_numbers_font_size, anchor="rm")
    
    #If the notebook pages are not generated in duplex mode or 
    #if the current page is left-facing (the value of "current_page_index"
    #is odd, as the index 0 corresponds to the page 1, which is right-facing),
    #and if the "do_write_page_numbers" variable is set to "True", then the
    #page numbers will be written with "lm" text anchoring in the lower left 
    #corners of the pages.    
    elif do_write_page_numbers:
        
        page_number_outer_margin_x = quarter_inch_margin_pixels_at_300_dpi

        grid_template_editable.text((page_number_outer_margin_x, page_number_middle_y),
        str(starting_page_number + current_page_index), fill=page_numbers_text_color_rgb_tuple_string, 
        font=page_numbers_font, font_size=page_numbers_font_size, anchor="lm")
    
    #===================================================================================
    #SAVING PDF FILE
    #===================================================================================   
    notebook_pages_path = os.path.join(cwd, f"Notebook Pages ({current_US_Letter_or_A4_format_string}).pdf")
    
    if current_page_index == 0:    
        if os.path.exists(notebook_pages_path):
            os.remove(notebook_pages_path)
        grid_template.save(notebook_pages_path, quality=pdf_quality_percentage, resolution=300)
    else:
        grid_template.save(notebook_pages_path, append=True, quality=pdf_quality_percentage, resolution=300)

    return
    
 
#The function "generate_grid_pdf()" will 
#generate the printable Braille cell grid
#PDF template.
def generate_grid_pdf(json_settings_dictionary, 
        json_default_settings_dictionary): 
    
    #The function "get_user_settings()" will retrieve the current settings from the 
    #"json_settings_dictionary" and store them into some variables that will be returned.
    #If any of these values are invalid, the default setting found in the dictionary 
    #"json_default_settings_dictionary" will be used instead.
    (
        scan_dpi,
        brightness_level,
        contrast_level,
        paper_color_filter_threshold,
        current_US_Letter_or_A4_format_string,
        braille_cell_line_pixel_width,
        braille_cell_line_color_rgb_tuple_string,
        page_numbers_text_color_rgb_tuple_string,
        number_of_standard_deviations_for_detecting_dots,
        generate_notebook_pages_in_duplex_mode,
        number_of_pages,
        starting_page_number,
        do_write_page_numbers,
        page_numbers_font_size,
        page_numbers_font,
        is_A4_format_selected,
        template_pixel_width_at_300_dpi,
        template_pixel_height_at_300_dpi,
        scan_dpi_correction_factor,
        bottom_y_coordinate_for_scanning_for_black_squares,
        pdf_quality_percentage,
        ocr_output_file_format,
        is_auto_collate_mode_on,
        current_braille_mode
    ) = (
        get_user_settings(json_settings_dictionary, 
        json_default_settings_dictionary))
    
    #The function "get_terminal_dimensions()" will return the number of columns 
    #and rows in the console, to allow to properly format the text and dividers.
    columns, lines = get_terminal_dimensions()
    
    print("\n\n" + textwrap.fill(f"Currently generating a total of {number_of_pages} Braille notebook page{'s' * (number_of_pages > 1)} in {current_US_Letter_or_A4_format_string} format:", width = columns))
    print("")
    
    #The function "generate_notebook_page()" will 
    #generate a notebook page and save it as a PDF 
    #file, or append it to an existing PDF file.
    with alive_bar(number_of_pages) as bar:
        for i in range(number_of_pages):
                    
            generate_notebook_page(
                scan_dpi,
                brightness_level,
                contrast_level,
                paper_color_filter_threshold,
                current_US_Letter_or_A4_format_string,
                braille_cell_line_pixel_width,
                braille_cell_line_color_rgb_tuple_string,
                page_numbers_text_color_rgb_tuple_string,
                generate_notebook_pages_in_duplex_mode,
                i,
                starting_page_number,
                do_write_page_numbers,
                page_numbers_font_size,
                page_numbers_font,
                is_A4_format_selected,
                template_pixel_width_at_300_dpi,
                template_pixel_height_at_300_dpi,
                scan_dpi_correction_factor,
                bottom_y_coordinate_for_scanning_for_black_squares,
                pdf_quality_percentage
            )
            
            bar()

    #The function "get_terminal_dimensions()" will return the number of columns 
    #and rows in the console, to allow to properly format the text and dividers.
    columns, lines = get_terminal_dimensions()

    print("\n" + textwrap.fill(f"Successfully generated your {current_US_Letter_or_A4_format_string} blank notebook pages PDF document in the 'BrailleReader' folder.", width = columns))

    input(press_any_key_string)
    
    return json_settings_dictionary


#The "set_dpi()" function will set the 
#resolution at which the scans were made.
def set_dpi(json_settings_key, json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name):

    global is_in_sub_submenu
    is_in_sub_submenu = True

    while is_in_sub_submenu:
        try:
            #The "clear_screen()" function will clear the CLI screen
            #using the appropriate command depending on the operating system.
            clear_screen()

            print("=== Set the Scan Resolution in DPI ===\n\n")

            #The function "get_terminal_dimensions()" will return the number of columns 
            #and rows in the console, to allow to properly format the text and dividers.
            columns, lines = get_terminal_dimensions()

            print(f"Current Setting: {json_settings_dictionary[json_settings_key]} | Default: {json_default_settings_dictionary[json_settings_key]}.\n")

            textwrapped_instructions_string = textwrap.fill(dpi_setting_comment_string, width=columns)
            textwrapped_input_string = textwrap.fill("Enter the DPI resolution of the scans (integer value 100 or above), or select one of the above options:", width=columns)

            print(textwrapped_instructions_string + " ")
            print(f"\n[r] Reset to the Default Setting\n[b] Scan Processing Settings Menu\n[m] Main Menu\n[q] Quit\n")
            choice = input(textwrapped_input_string + " ").strip().lower()

            if choice == "":
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("").
                continue
            elif choice == "m":
                #The function "back_to_main_menu_function()"
                #will set the Boolean flags "is_in_submenu" and 
                #"is_in_sub_submenu" to "False", which will break the submenu
                #"while" loops and return to the main menu.
                back_to_main_menu_function(json_settings_dictionary)
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("m").
                continue
            elif choice == "b":
                is_in_sub_submenu = False
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("b").
                continue
            elif choice == "r":
                #The "reset_to_default_setting()" function will reset the setting to its default value
                #found while accessing the value of the "json_default_settings_dictionary" dictionary 
                #with the key "setting_label_key". 
                #The "True" return value (if used) will break the submenu
                #loop and allow to return to the main menu or
                #the nested menu.
                json_settings_dictionary = reset_to_default_setting(json_settings_key, json_settings_dictionary, 
                    json_default_settings_dictionary, json_settings_file_path_name)
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("r").
                continue
            elif choice == "q":
                quit_function()
            user_input = int(choice)
            if user_input >= 100:
                #The "set_numeric_setting()" function will set the value of the setting found while accessing
                #the "json_settings_dictionary" dictionary with the key "setting_label_key" to the provided
                #value ("setting_value"). 
                json_settings_dictionary = set_numeric_setting(user_input, json_settings_key, json_settings_dictionary, 
                json_settings_file_path_name)
            else:
                input("\nInvalid choice, press any key to continue.") 
        except ValueError:
            input("\nInvalid choice, press any key to continue.")
    return json_settings_dictionary


def set_braille_dot_detection_multiplier(json_settings_key, json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name):

    global is_in_sub_submenu
    is_in_sub_submenu = True

    while is_in_sub_submenu:
        try:
            #The "clear_screen()" function will clear the CLI screen
            #using the appropriate command depending on the operating system.
            clear_screen()

            print("=== Set the Braille Dot Detection Multiplier ===\n\n")

            #The function "get_terminal_dimensions()" will return the number of columns 
            #and rows in the console, to allow to properly format the text and dividers.
            columns, lines = get_terminal_dimensions()

            print(f"Current Setting: {json_settings_dictionary[json_settings_key]} | Default: {json_default_settings_dictionary[json_settings_key]}.\n")

            textwrapped_instructions_string = textwrap.fill(number_of_standard_deviations_for_detecting_dots_comment_string, width=columns)
            textwrapped_input_string = textwrap.fill("Enter the multiplier (above zero), or select one of the above options:", width=columns)

            print(textwrapped_instructions_string + " ")
            print(f"\n[r] Reset to the Default Setting\n[b] Scan Processing Settings Menu\n[m] Main Menu\n[q] Quit\n")
            choice = input(textwrapped_input_string + " ").strip().lower()

            if choice == "":
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("").
                continue
            elif choice == "m":
                #The function "back_to_main_menu_function()"
                #will set the Boolean flags "is_in_submenu" and 
                #"is_in_sub_submenu" to "False", which will break the submenu
                #"while" loops and return to the main menu.
                back_to_main_menu_function(json_settings_dictionary)
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("m").
                continue
            elif choice == "b":
                is_in_sub_submenu = False
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("b").
                continue
            elif choice == "r":
                #The "reset_to_default_setting()" function will reset the setting to its default value
                #found while accessing the value of the "json_default_settings_dictionary" dictionary 
                #with the key "setting_label_key". 
                #The "True" return value (if used) will break the submenu
                #loop and allow to return to the main menu or
                #the nested menu.
                json_settings_dictionary = reset_to_default_setting(json_settings_key, json_settings_dictionary, 
                    json_default_settings_dictionary, json_settings_file_path_name)
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("r").
                continue
            elif choice == "q":
                quit_function()
            user_input = float(choice)
            if user_input > 0:
                #The "set_numeric_setting()" function will set the value of the setting found while accessing
                #the "json_settings_dictionary" dictionary with the key "setting_label_key" to the provided
                #value ("setting_value"). 
                json_settings_dictionary = set_numeric_setting(user_input, json_settings_key, json_settings_dictionary, 
                json_settings_file_path_name)
            else:
                input("\nInvalid choice, press any key to continue.") 
        except ValueError:
            input("\nInvalid choice, press any key to continue.")
    return json_settings_dictionary


#The "set_brightness_level()" function will set 
#the number of RGB units that will be applied to 
#each channel during the brightness transformation.
def set_brightness_level(json_settings_key, json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name):

    global is_in_sub_submenu
    is_in_sub_submenu = True

    while is_in_sub_submenu:
        try:
            #The "clear_screen()" function will clear the CLI screen
            #using the appropriate command depending on the operating system.
            clear_screen()

            print("=== Set the Brightness Level ===\n\n")

            #The function "get_terminal_dimensions()" will return the number of columns 
            #and rows in the console, to allow to properly format the text and dividers.
            columns, lines = get_terminal_dimensions()

            print(f"Current Setting: {json_settings_dictionary[json_settings_key]} | Default: {json_default_settings_dictionary[json_settings_key]}.\n")

            textwrapped_instructions_string = textwrap.fill(brightness_level_comment_string, width=columns)
            textwrapped_input_string = textwrap.fill("Enter the brightness level (integer value between -255 and 255, with a value of zero resulting in no brightness adjustments), or select one of the above options:", width=columns)

            print(textwrapped_instructions_string + " ")
            print(f"\n[r] Reset to the Default Setting\n[b] Scan Processing Settings Menu\n[m] Main Menu\n[q] Quit\n")
            choice = input(textwrapped_input_string + " ").strip().lower()

            if choice == "":
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("").
                continue
            elif choice == "m":
                #The function "back_to_main_menu_function()"
                #will set the Boolean flags "is_in_submenu" and 
                #"is_in_sub_submenu" to "False", which will break the submenu
                #"while" loops and return to the main menu.
                back_to_main_menu_function(json_settings_dictionary)
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("m").
                continue
            elif choice == "b":
                is_in_sub_submenu = False
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("b").
                continue
            elif choice == "r":
                #The "reset_to_default_setting()" function will reset the setting to its default value
                #found while accessing the value of the "json_default_settings_dictionary" dictionary 
                #with the key "setting_label_key". 
                #The "True" return value (if used) will break the submenu
                #loop and allow to return to the main menu or
                #the nested menu.
                json_settings_dictionary = reset_to_default_setting(json_settings_key, json_settings_dictionary, 
                    json_default_settings_dictionary, json_settings_file_path_name)
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("r").
                continue
            elif choice == "q":
                quit_function()
            user_input = int(choice)
            if user_input >= -255 and user_input <= 255:
                #The "set_numeric_setting()" function will set the value of the setting found while accessing
                #the "json_settings_dictionary" dictionary with the key "setting_label_key" to the provided
                #value ("setting_value"). 
                json_settings_dictionary = set_numeric_setting(user_input, json_settings_key, json_settings_dictionary, 
                json_settings_file_path_name)
            else:
                input("\nInvalid choice, press any key to continue.") 
        except ValueError:
            input("\nInvalid choice, press any key to continue.")
    return json_settings_dictionary


#The "set_contrast_level()" function will set 
#the number of RGB units that will be applied to 
#each channel during the brightness transformation.
def set_contrast_level(json_settings_key, json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name):

    global is_in_sub_submenu
    is_in_sub_submenu = True

    while is_in_sub_submenu:
        try:
            #The "clear_screen()" function will clear the CLI screen
            #using the appropriate command depending on the operating system.
            clear_screen()

            print("=== Set the Contrast Level ===\n\n")

            #The function "get_terminal_dimensions()" will return the number of columns 
            #and rows in the console, to allow to properly format the text and dividers.
            columns, lines = get_terminal_dimensions()

            print(f"Current Setting: {json_settings_dictionary[json_settings_key]} | Default: {json_default_settings_dictionary[json_settings_key]}.\n")

            textwrapped_instructions_string = textwrap.fill(contrast_level_comment_string, width=columns)
            textwrapped_input_string = textwrap.fill("Enter the contrast level (zero and above, with 1.0 resulting in no contrast adjustments), or select one of the above options:", width=columns)

            print(textwrapped_instructions_string + " ")
            print(f"\n[r] Reset to the Default Setting\n[b] Scan Processing Settings Menu\n[m] Main Menu\n[q] Quit\n")
            choice = input(textwrapped_input_string + " ").strip().lower()

            if choice == "":
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("").
                continue
            elif choice == "m":
                #The function "back_to_main_menu_function()"
                #will set the Boolean flags "is_in_submenu" and 
                #"is_in_sub_submenu" to "False", which will break the submenu
                #"while" loops and return to the main menu.
                back_to_main_menu_function(json_settings_dictionary)
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("m").
                continue
            elif choice == "b":
                is_in_sub_submenu = False
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("b").
                continue
            elif choice == "r":
                #The "reset_to_default_setting()" function will reset the setting to its default value
                #found while accessing the value of the "json_default_settings_dictionary" dictionary 
                #with the key "setting_label_key". 
                #The "True" return value (if used) will break the submenu
                #loop and allow to return to the main menu or
                #the nested menu.
                json_settings_dictionary = reset_to_default_setting(json_settings_key, json_settings_dictionary, 
                    json_default_settings_dictionary, json_settings_file_path_name)
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("r").
                continue
            elif choice == "q":
                quit_function()
            user_input = float(choice)
            if user_input >= 0:
                #The "set_numeric_setting()" function will set the value of the setting found while accessing
                #the "json_settings_dictionary" dictionary with the key "setting_label_key" to the provided
                #value ("setting_value"). 
                json_settings_dictionary = set_numeric_setting(user_input, json_settings_key, json_settings_dictionary, 
                json_settings_file_path_name)
            else:
                input("\nInvalid choice, press any key to continue.") 
        except ValueError:
            input("\nInvalid choice, press any key to continue.")
    return json_settings_dictionary


#The "set_paper_color_grayscale_filter_threshold()" function will set 
#the RGB channel value above which it will be set to 255.
def set_paper_color_grayscale_filter_threshold(json_settings_key, json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name):

    global is_in_sub_submenu
    is_in_sub_submenu = True

    while is_in_sub_submenu:
        try:
            #The "clear_screen()" function will clear the CLI screen
            #using the appropriate command depending on the operating system.
            clear_screen()

            print("=== Set the Paper Color Filter Threshold ===\n\n")

            #The function "get_terminal_dimensions()" will return the number of columns 
            #and rows in the console, to allow to properly format the text and dividers.
            columns, lines = get_terminal_dimensions()

            print(f"Current Setting: {json_settings_dictionary[json_settings_key]} | Default: {json_default_settings_dictionary[json_settings_key]}.\n")

            textwrapped_instructions_string = textwrap.fill(paper_color_filter_threshold_comment_string, width=columns)
            textwrapped_input_string = textwrap.fill("Enter the threshold value (integer between 0 and 255, with 255 resulting in no filter adjustments), or select one of the above options:", width=columns)

            print(textwrapped_instructions_string + " ")
            print(f"\n[r] Reset to the Default Setting\n[b] Scan Processing Settings Menu\n[m] Main Menu\n[q] Quit\n")
            choice = input(textwrapped_input_string + " ").strip().lower()

            if choice == "":
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("").
                continue
            elif choice == "m":
                #The function "back_to_main_menu_function()"
                #will set the Boolean flags "is_in_submenu" and 
                #"is_in_sub_submenu" to "False", which will break the submenu
                #"while" loops and return to the main menu.
                back_to_main_menu_function(json_settings_dictionary)
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("m").
                continue
            elif choice == "b":
                is_in_sub_submenu = False
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("b").
                continue
            elif choice == "r":
                #The "reset_to_default_setting()" function will reset the setting to its default value
                #found while accessing the value of the "json_default_settings_dictionary" dictionary 
                #with the key "setting_label_key". 
                #The "True" return value (if used) will break the submenu
                #loop and allow to return to the main menu or
                #the nested menu.
                json_settings_dictionary = reset_to_default_setting(json_settings_key, json_settings_dictionary, 
                    json_default_settings_dictionary, json_settings_file_path_name)
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("r").
                continue
            elif choice == "q":
                quit_function()
            user_input = int(choice)
            if user_input >= 0 and user_input <= 255:
                #The "set_numeric_setting()" function will set the value of the setting found while accessing
                #the "json_settings_dictionary" dictionary with the key "setting_label_key" to the provided
                #value ("setting_value"). 
                json_settings_dictionary = set_numeric_setting(user_input, json_settings_key, json_settings_dictionary, 
                json_settings_file_path_name)
            else:
                input("\nInvalid choice, press any key to continue.") 
        except ValueError:
            input("\nInvalid choice, press any key to continue.")
    return json_settings_dictionary


def set_ocr_output_file_format(json_settings_key, json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name):

    global is_in_sub_submenu
    is_in_sub_submenu = True

    while is_in_sub_submenu:
        try:
            #The "clear_screen()" function will clear the CLI screen
            #using the appropriate command depending on the operating system.
            clear_screen()

            print("=== Set the OCR Output File Format ===\n\n")

            #The function "get_terminal_dimensions()" will return the number of columns 
            #and rows in the console, to allow to properly format the text and dividers.
            columns, lines = get_terminal_dimensions()

            print(f"Current Setting: {json_settings_dictionary[json_settings_key]} | Default: {json_default_settings_dictionary[json_settings_key]}.\n")

            textwrapped_instructions_string = textwrap.fill(ocr_output_file_format_comment_string, width=columns)
            textwrapped_input_string = textwrap.fill("Enter the output format (1 for RTF or 2 for TXT), or select one of the above options:", width=columns)

            print(textwrapped_instructions_string + " ")
            print(f"\n[r] Reset to the Default Setting\n[b] Scan Processing Settings Menu\n[m] Main Menu\n[q] Quit\n")
            choice = input(textwrapped_input_string + " ").strip().lower()

            if choice == "":
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("").
                continue
            elif choice == "m":
                #The function "back_to_main_menu_function()"
                #will set the Boolean flags "is_in_submenu" and 
                #"is_in_sub_submenu" to "False", which will break the submenu
                #"while" loops and return to the main menu.
                back_to_main_menu_function(json_settings_dictionary)
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("m").
                continue
            elif choice == "b":
                is_in_sub_submenu = False
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("b").
                continue
            elif choice == "r":
                #The "reset_to_default_setting()" function will reset the setting to its default value
                #found while accessing the value of the "json_default_settings_dictionary" dictionary 
                #with the key "setting_label_key". 
                #The "True" return value (if used) will break the submenu
                #loop and allow to return to the main menu or
                #the nested menu.
                json_settings_dictionary = reset_to_default_setting(json_settings_key, json_settings_dictionary, 
                    json_default_settings_dictionary, json_settings_file_path_name)
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("r").
                continue
            elif choice == "q":
                quit_function()
            user_input = int(choice)
            #The user will chose the OCR output file format using the numbers 1 ("RTF") or 2 ("TXT"), which 
            #will be used as keys to access the "dict_of_ocr_output_file_format_number_keys_to_string_values"
            #dictionary and retrieve the corresponding file format string.
            if user_input in [1, 2]:
                setting_value = dict_of_ocr_output_file_format_number_keys_to_string_values[user_input] 
                json_settings_dictionary[json_settings_key] = setting_value
                #The function "atomic_save()" will create a temporary JSON file with the updated changes.
                #If the files is created successfully, then the files will be swapped. If a problem is 
                #encountered, the temp file will be unlinked and an error log will be reported.
                atomic_save(json_settings_dictionary, json_settings_file_path_name)   
            else:
                input("\nInvalid choice, press any key to continue.") 
        except ValueError:
            input("\nInvalid choice, press any key to continue.")
    return json_settings_dictionary
    
    
def set_current_braille_mode(json_settings_key, json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name):

    global is_in_sub_submenu
    is_in_sub_submenu = True

    while is_in_sub_submenu:
        try:
            #The "clear_screen()" function will clear the CLI screen
            #using the appropriate command depending on the operating system.
            clear_screen()

            print("=== Set the Current Braille Mode ===\n\n")

            #The function "get_terminal_dimensions()" will return the number of columns 
            #and rows in the console, to allow to properly format the text and dividers.
            columns, lines = get_terminal_dimensions()

            print(f"Current Setting: {json_settings_dictionary[json_settings_key]} | Default: {json_default_settings_dictionary[json_settings_key]}.\n")

            textwrapped_instructions_string = textwrap.fill(current_braille_mode_comment_string, width=columns)
            textwrapped_input_string = textwrap.fill("Enter the Braille mode number (1, 2 or 3), or select one of the above options:", width=columns)

            print(textwrapped_instructions_string + " ")
            print(f"\n[r] Reset to the Default Setting\n[b] Scan Processing Settings Menu\n[m] Main Menu\n[q] Quit\n")
            choice = input(textwrapped_input_string + " ").strip().lower()

            if choice == "":
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("").
                continue
            elif choice == "m":
                #The function "back_to_main_menu_function()"
                #will set the Boolean flags "is_in_submenu" and 
                #"is_in_sub_submenu" to "False", which will break the submenu
                #"while" loops and return to the main menu.
                back_to_main_menu_function(json_settings_dictionary)
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("m").
                continue
            elif choice == "b":
                is_in_sub_submenu = False
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("b").
                continue
            elif choice == "r":
                #The "reset_to_default_setting()" function will reset the setting to its default value
                #found while accessing the value of the "json_default_settings_dictionary" dictionary 
                #with the key "setting_label_key". 
                #The "True" return value (if used) will break the submenu
                #loop and allow to return to the main menu or
                #the nested menu.
                json_settings_dictionary = reset_to_default_setting(json_settings_key, json_settings_dictionary, 
                    json_default_settings_dictionary, json_settings_file_path_name)
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("r").
                continue
            elif choice == "q":
                quit_function()
            user_input = int(choice)
            #The user will chose the Braille mode using the numbers 1-3, which will be used 
            #as keys to access the "dict_of_coding_mode_number_keys_to_coding_mode_string_values"
            #dictionary and retrieve the corresponding Braile mode's label string.
            if user_input in [1, 2, 3]:
                setting_value = dict_of_coding_mode_number_keys_to_coding_mode_string_values[user_input] 
                json_settings_dictionary[json_settings_key] = setting_value
                #The function "atomic_save()" will create a temporary JSON file with the updated changes.
                #If the files is created successfully, then the files will be swapped. If a problem is 
                #encountered, the temp file will be unlinked and an error log will be reported.
                atomic_save(json_settings_dictionary, json_settings_file_path_name)   
            else:
                input("\nInvalid choice, press any key to continue.") 
        except ValueError:
            input("\nInvalid choice, press any key to continue.")
    return json_settings_dictionary   

#The "scan_processing_settings_menu()" function will run a "while is_in_submenu"
#loop that will allow the user to navigate the menu, and the loop will 
#be broken out of when they select the "Quit" option.
def scan_processing_settings_menu(json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name):

    global is_in_submenu
    is_in_submenu = True

    while is_in_submenu:
        #The "clear_screen()" function will clear the CLI screen
        #using the appropriate command depending on the operating system.
        clear_screen()

        #The function "get_terminal_dimensions()" will return the number of columns 
        #and rows in the console, to allow to properly format the text and dividers.
        columns, lines = get_terminal_dimensions()

        textwrapped_toggle_string = textwrap.fill(auto_collate_mode_comment_string, width=columns)

        if (json_settings_dictionary["Auto Collate Mode"]):
            auto_collate_mode_state = "ON"
        else:
            auto_collate_mode_state = "OFF"

        scan_processing_settings_menu_actions_dict = {
        "1": [f"Scan Resolution in DPI ({json_settings_dictionary["Scan Resolution in DPI"]})", set_dpi, ("Scan Resolution in DPI", json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name)],
        "2": [f"Braille Dot Detection Multiplier ({json_settings_dictionary["Braille Dot Detection Multiplier"]})", set_braille_dot_detection_multiplier, ("Braille Dot Detection Multiplier", json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name)], 
        "3": [f"Brightness Level ({json_settings_dictionary["Brightness Level"]})", set_brightness_level, ("Brightness Level", json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name)],
        "4": [f"Contrast Level ({json_settings_dictionary["Contrast Level"]})", set_contrast_level, ("Contrast Level", json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name)],
        "5": [f"Paper Color Filter Threshold ({json_settings_dictionary["Paper Color Filter Threshold"]})", set_paper_color_grayscale_filter_threshold, ("Paper Color Filter Threshold", json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name)],
        "6": [f"OCR Output File Format ({json_settings_dictionary["OCR Output File Format"]})", set_ocr_output_file_format, ("OCR Output File Format", json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name)],
        "7": [f"Current Braille Mode ({json_settings_dictionary["Current Braille Mode"]})", set_current_braille_mode, ("Current Braille Mode", json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name)],
        "t": ["Toggle Auto Collate Mode On/Off", toggle_boolean_setting, ("Auto Collate Mode", json_settings_dictionary, json_settings_file_path_name)],
        "m": ["Main Menu", back_to_main_menu_function, (json_settings_dictionary,)],
        "q": ["Quit", quit_function, ()]}

        #The function "textwrap_action_strings_in_menu_action_dict()", which takes in 
        #a menu action dictionary comprised of one character keys and values made up
        #of a three-member tuple (action string, function, function arguments).
        #The action strings ("value[0]") will be textwrapped and the modified
        #dictionary will be returned.
        scan_processing_settings_menu_actions_dict = textwrap_action_strings_in_menu_action_dict(scan_processing_settings_menu_actions_dict)

        print("=== Scan Processing Settings Menu ===\n\n")

        #The function "get_terminal_dimensions()" will return the number of columns 
        #and rows in the console, to allow to properly format the text and dividers.
        columns, lines = get_terminal_dimensions()

        print(f"Auto collate mode is currently turned {auto_collate_mode_state}{" (Default value)" * (not json_settings_dictionary["Auto Collate Mode"])}.\n")

        print(textwrapped_toggle_string + "\n")

        print(textwrap.fill("This menu will allow you to specify the settings for the Optical Character Recognition (OCR) of the Braille scans. Further details are available in the submenu options, or in the 'README.txt' file.", width=columns) + "\n")

        #The function "run_menu" will retrieve and call the function
        #at the appropriate choice key in the "menu_actions_dict"
        json_settings_dictionary = run_menu(scan_processing_settings_menu_actions_dict, json_settings_dictionary)
    return json_settings_dictionary 


def set_total_number_of_notebook_pages_to_generate(json_settings_key, json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name):

    global is_in_sub_submenu
    is_in_sub_submenu = True

    while is_in_sub_submenu:
        try:
            #The "clear_screen()" function will clear the CLI screen
            #using the appropriate command depending on the operating system.
            clear_screen()

            print("=== Set the Total Number of Notebook Pages to Generate ===\n\n")

            #The function "get_terminal_dimensions()" will return the number of columns 
            #and rows in the console, to allow to properly format the text and dividers.
            columns, lines = get_terminal_dimensions()

            print(f"Current Setting: {json_settings_dictionary[json_settings_key]} | Default: {json_default_settings_dictionary[json_settings_key]}.\n")

            textwrapped_instructions_string = textwrap.fill(number_of_pages_comment_string, width=columns)
            textwrapped_input_string = textwrap.fill("Enter the total number of pages (integer above zero), or select one of the above options:", width=columns)

            print(textwrapped_instructions_string + " ")
            print(f"\n[r] Reset to the Default Setting\n[b] Braille Notebook Pages PDF Settings Menu\n[m] Main Menu\n[q] Quit\n")
            choice = input(textwrapped_input_string + " ").strip().lower()

            if choice == "":
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("").
                continue
            elif choice == "m":
                #The function "back_to_main_menu_function()"
                #will set the Boolean flags "is_in_submenu" and 
                #"is_in_sub_submenu" to "False", which will break the submenu
                #"while" loops and return to the main menu.
                back_to_main_menu_function(json_settings_dictionary)
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("m").
                continue
            elif choice == "b":
                is_in_sub_submenu = False
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("b").
                continue
            elif choice == "r":
                #The "reset_to_default_setting()" function will reset the setting to its default value
                #found while accessing the value of the "json_default_settings_dictionary" dictionary 
                #with the key "setting_label_key". 
                #The "True" return value (if used) will break the submenu
                #loop and allow to return to the main menu or
                #the nested menu.
                json_settings_dictionary = reset_to_default_setting(json_settings_key, json_settings_dictionary, 
                    json_default_settings_dictionary, json_settings_file_path_name)
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("r").
                continue
            elif choice == "q":
                quit_function()
            user_input = int(choice)
            if user_input > 0:
                #The "set_numeric_setting()" function will set the value of the setting found while accessing
                #the "json_settings_dictionary" dictionary with the key "setting_label_key" to the provided
                #value ("setting_value"). 
                json_settings_dictionary = set_numeric_setting(user_input, json_settings_key, json_settings_dictionary, 
                json_settings_file_path_name)
            else:
                input("\nInvalid choice, press any key to continue.") 
        except ValueError:
            input("\nInvalid choice, press any key to continue.")
    return json_settings_dictionary


def set_notebook_starting_page_number(json_settings_key, json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name):

    global is_in_sub_submenu
    is_in_sub_submenu = True

    while is_in_sub_submenu:
        try:
            #The "clear_screen()" function will clear the CLI screen
            #using the appropriate command depending on the operating system.
            clear_screen()

            print("=== Set the Notebook Starting Page Number ===\n\n")

            #The function "get_terminal_dimensions()" will return the number of columns 
            #and rows in the console, to allow to properly format the text and dividers.
            columns, lines = get_terminal_dimensions()

            print(f"Current Setting: {json_settings_dictionary[json_settings_key]} | Default: {json_default_settings_dictionary[json_settings_key]}.\n")

            textwrapped_instructions_string = textwrap.fill(starting_page_number_comment_string, width=columns)
            textwrapped_input_string = textwrap.fill("Enter the starting page number (integer above zero), or select one of the above options:", width=columns)

            print(textwrapped_instructions_string + " ")
            print(f"\n[r] Reset to the Default Setting\n[b] Braille Notebook Pages PDF Settings Menu\n[m] Main Menu\n[q] Quit\n")
            choice = input(textwrapped_input_string + " ").strip().lower()

            if choice == "":
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("").
                continue
            elif choice == "m":
                #The function "back_to_main_menu_function()"
                #will set the Boolean flags "is_in_submenu" and 
                #"is_in_sub_submenu" to "False", which will break the submenu
                #"while" loops and return to the main menu.
                back_to_main_menu_function(json_settings_dictionary)
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("m").
                continue
            elif choice == "b":
                is_in_sub_submenu = False
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("b").
                continue
            elif choice == "r":
                #The "reset_to_default_setting()" function will reset the setting to its default value
                #found while accessing the value of the "json_default_settings_dictionary" dictionary 
                #with the key "setting_label_key". 
                #The "True" return value (if used) will break the submenu
                #loop and allow to return to the main menu or
                #the nested menu.
                json_settings_dictionary = reset_to_default_setting(json_settings_key, json_settings_dictionary, 
                    json_default_settings_dictionary, json_settings_file_path_name)
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("r").
                continue
            elif choice == "q":
                quit_function()
            user_input = int(choice)
            if user_input > 0:
                #The "set_numeric_setting()" function will set the value of the setting found while accessing
                #the "json_settings_dictionary" dictionary with the key "setting_label_key" to the provided
                #value ("setting_value"). 
                json_settings_dictionary = set_numeric_setting(user_input, json_settings_key, json_settings_dictionary, 
                json_settings_file_path_name)
            else:
                input("\nInvalid choice, press any key to continue.") 
        except ValueError:
            input("\nInvalid choice, press any key to continue.")
    return json_settings_dictionary


def set_a4_or_us_letter_format(json_settings_key, json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name):

    global is_in_sub_submenu
    is_in_sub_submenu = True

    while is_in_sub_submenu:
        try:
            #The "clear_screen()" function will clear the CLI screen
            #using the appropriate command depending on the operating system.
            clear_screen()

            print("=== Set the A4 or US Letter Format Selection ===\n\n")

            #The function "get_terminal_dimensions()" will return the number of columns 
            #and rows in the console, to allow to properly format the text and dividers.
            columns, lines = get_terminal_dimensions()

            print(f"Current Setting: {json_settings_dictionary[json_settings_key]} | Default: {json_default_settings_dictionary[json_settings_key]}.\n")

            textwrapped_instructions_string = textwrap.fill(current_US_Letter_or_A4_format_string_comment_string, width=columns)
            textwrapped_input_string = textwrap.fill("Enter the page format (1 for US Letter or 2 for A4), or select one of the above options:", width=columns)

            print(textwrapped_instructions_string + " ")
            print(f"\n[r] Reset to the Default Setting\n[b] Braille Notebook Pages PDF Settings Menu\n[m] Main Menu\n[q] Quit\n")
            choice = input(textwrapped_input_string + " ").strip().lower()

            if choice == "":
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("").
                continue
            elif choice == "m":
                #The function "back_to_main_menu_function()"
                #will set the Boolean flags "is_in_submenu" and 
                #"is_in_sub_submenu" to "False", which will break the submenu
                #"while" loops and return to the main menu.
                back_to_main_menu_function(json_settings_dictionary)
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("m").
                continue
            elif choice == "b":
                is_in_sub_submenu = False
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("b").
                continue
            elif choice == "r":
                #The "reset_to_default_setting()" function will reset the setting to its default value
                #found while accessing the value of the "json_default_settings_dictionary" dictionary 
                #with the key "setting_label_key". 
                #The "True" return value (if used) will break the submenu
                #loop and allow to return to the main menu or
                #the nested menu.
                json_settings_dictionary = reset_to_default_setting(json_settings_key, json_settings_dictionary, 
                    json_default_settings_dictionary, json_settings_file_path_name)
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("r").
                continue
            elif choice == "q":
                quit_function()
            user_input = int(choice)
            #The user will chose the page format using the numbers 1 or 2, which will be used 
            #as keys to access the "dict_of_a4_us_letter_format_number_keys_to_string_values"
            #dictionary and retrieve the corresponding Braile mode's label string, where 
            #"US Letter" maps to the key 1 and "A4" to 2.
            if user_input in [1, 2]:
                setting_value = dict_of_a4_us_letter_format_number_keys_to_string_values[user_input] 
                json_settings_dictionary[json_settings_key] = setting_value
                #The function "atomic_save()" will create a temporary JSON file with the updated changes.
                #If the files is created successfully, then the files will be swapped. If a problem is 
                #encountered, the temp file will be unlinked and an error log will be reported.
                atomic_save(json_settings_dictionary, json_settings_file_path_name)   
            else:
                input("\nInvalid choice, press any key to continue.") 
        except ValueError:
            input("\nInvalid choice, press any key to continue.")
    return json_settings_dictionary 


def set_braille_cell_line_pixel_width(json_settings_key, json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name):

    global is_in_sub_submenu
    is_in_sub_submenu = True

    while is_in_sub_submenu:
        try:
            #The "clear_screen()" function will clear the CLI screen
            #using the appropriate command depending on the operating system.
            clear_screen()

            print("=== Set the Braille Cell Line Pixel Width ===\n\n")

            #The function "get_terminal_dimensions()" will return the number of columns 
            #and rows in the console, to allow to properly format the text and dividers.
            columns, lines = get_terminal_dimensions()

            print(f"Current Setting: {json_settings_dictionary[json_settings_key]} | Default: {json_default_settings_dictionary[json_settings_key]}.\n")

            textwrapped_instructions_string = textwrap.fill(braille_cell_line_pixel_width_comment_string, width=columns)
            textwrapped_input_string = textwrap.fill("Enter the Braille cell line width (integer above zero), or select one of the above options:", width=columns)

            print(textwrapped_instructions_string + " ")
            print(f"\n[r] Reset to the Default Setting\n[b] Braille Notebook Pages PDF Settings Menu\n[m] Main Menu\n[q] Quit\n")
            choice = input(textwrapped_input_string + " ").strip().lower()

            if choice == "":
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("").
                continue
            elif choice == "m":
                #The function "back_to_main_menu_function()"
                #will set the Boolean flags "is_in_submenu" and 
                #"is_in_sub_submenu" to "False", which will break the submenu
                #"while" loops and return to the main menu.
                back_to_main_menu_function(json_settings_dictionary)
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("m").
                continue
            elif choice == "b":
                is_in_sub_submenu = False
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("b").
                continue
            elif choice == "r":
                #The "reset_to_default_setting()" function will reset the setting to its default value
                #found while accessing the value of the "json_default_settings_dictionary" dictionary 
                #with the key "setting_label_key". 
                #The "True" return value (if used) will break the submenu
                #loop and allow to return to the main menu or
                #the nested menu.
                json_settings_dictionary = reset_to_default_setting(json_settings_key, json_settings_dictionary, 
                    json_default_settings_dictionary, json_settings_file_path_name)
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("r").
                continue
            elif choice == "q":
                quit_function()
            user_input = int(choice)
            if user_input > 0:
                #The "set_numeric_setting()" function will set the value of the setting found while accessing
                #the "json_settings_dictionary" dictionary with the key "setting_label_key" to the provided
                #value ("setting_value"). 
                json_settings_dictionary = set_numeric_setting(user_input, json_settings_key, json_settings_dictionary, 
                json_settings_file_path_name)
            else:
                input("\nInvalid choice, press any key to continue.") 
        except ValueError:
            input("\nInvalid choice, press any key to continue.")
    return json_settings_dictionary


def set_braille_cell_line_color(json_settings_key, json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name):

    global is_in_sub_submenu
    is_in_sub_submenu = True

    while is_in_sub_submenu:
        try:
            #The "clear_screen()" function will clear the CLI screen
            #using the appropriate command depending on the operating system.
            clear_screen()

            print("=== Set the Braille Cell Line RGB or Hex Code Color ===\n\n")

            #The function "get_terminal_dimensions()" will return the number of columns 
            #and rows in the console, to allow to properly format the text and dividers.
            columns, lines = get_terminal_dimensions()

            print(f"Current Setting: {json_settings_dictionary[json_settings_key]} | Default: {json_default_settings_dictionary[json_settings_key]}.\n")

            textwrapped_instructions_string = textwrap.fill(braille_cell_line_color_rgb_tuple_string_comment_string, width=columns)
            textwrapped_input_string = textwrap.fill("Enter the color (RGB values or hex code), or select one of the above options:", width=columns)

            print(textwrapped_instructions_string + " ")
            print(f"\n[r] Reset to the Default Setting\n[b] Braille Notebook Pages PDF Settings Menu\n[m] Main Menu\n[q] Quit\n")
            choice = input(textwrapped_input_string + " ").strip().lower()

            if choice == "":
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("").
                continue
            elif choice == "m":
                #The function "back_to_main_menu_function()"
                #will set the Boolean flags "is_in_submenu" and 
                #"is_in_sub_submenu" to "False", which will break the submenu
                #"while" loops and return to the main menu.
                back_to_main_menu_function(json_settings_dictionary)
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("m").
                continue
            elif choice == "b":
                is_in_sub_submenu = False
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("b").
                continue
            elif choice == "r":
                #The "reset_to_default_setting()" function will reset the setting to its default value
                #found while accessing the value of the "json_default_settings_dictionary" dictionary 
                #with the key "setting_label_key". 
                #The "True" return value (if used) will break the submenu
                #loop and allow to return to the main menu or
                #the nested menu.
                json_settings_dictionary = reset_to_default_setting(json_settings_key, json_settings_dictionary, 
                    json_default_settings_dictionary, json_settings_file_path_name)
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("r").
                continue
            elif choice == "q":
                quit_function()
            user_input = choice.strip()

            #The function "get_rgb_tuple_from_string()" will extract the R, G and B 
            #channel values from a comma-separated string of digits and return the 
            #tuple of RGB values if all of these values were comprised within the 
            #bounds of 0-255, inclusively, or "False" otherwise. If there were 
            #no regex matches for such a sequence to begin with, "None" will be returned.
            rgb_tuple = get_rgb_tuple_from_string(user_input)
            if rgb_tuple:
                rgb_tuple_string = f"rgb{str(rgb_tuple)}"
                json_settings_dictionary[json_settings_key] = rgb_tuple_string
                #The function "atomic_save()" will create a temporary JSON file with the updated changes.
                #If the files is created successfully, then the files will be swapped. If a problem is 
                #encountered, the temp file will be unlinked and an error log will be reported.
                atomic_save(json_settings_dictionary, json_settings_file_path_name)
            #The function "get_rgb_tuple_from_string()" will extract the R, G and B 
            #channel values from a comma-separated string of digits and return the 
            #tuple of RGB values if all of these values were comprised within the 
            #bounds of 0-255, inclusively, or "False" otherwise. If there were 
            #no regex matches for such a sequence to begin with, "None" will be returned.
            elif rgb_tuple == None:
                #The function "hex_2_rgba_tuple()" extracts a 
                #color Hex code from a string argument and returns 
                #the corresponding RGBA tuple, where an A channel 
                #value of 255 (fully opaque) being included if there 
                #was no transparency information in the hex code string.
                rgba_tuple = hex_2_rgb_tuple(user_input)
                if rgba_tuple:
                    #The function "get_rgb_tuple_from_string()" will extract the R, G and B 
                    #channel values from a comma-separated string of digits and return the 
                    #tuple of RGB values if all of these values were comprised within the 
                    #bounds of 0-255, inclusively, or "False" otherwise. If there were 
                    #no regex matches for such a sequence to begin with, "None" will be returned.
                    
                    #Calling this function will check that the RGB channels are 
                    #in the bounds of 0-255.
                    rgb_tuple = get_rgb_tuple_from_string(str(rgba_tuple))
                    if rgb_tuple:
                        rgb_tuple_string = f"rgb{str(rgb_tuple)}"
                        #The value of the "Graph Line RGB or Hex Code Color"
                        #key of "json_settings_dictionary" is set to the value 
                        #of "rgb_tuple_string" and the changes are then saved.                    
                        json_settings_dictionary[json_settings_key] = rgb_tuple_string
                        #The function "atomic_save()" will create a temporary JSON file with the updated changes.
                        #If the files is created successfully, then the files will be swapped. If a problem is 
                        #encountered, the temp file will be unlinked and an error log will be reported.
                        atomic_save(json_settings_dictionary, json_settings_file_path_name)
                else:
                    input("\nInvalid choice, press any key to continue.")
            #If the return value from "get_rgb_tuple_from_string()" was "False",
            #Then it means that the user has provided a tuple with some values 
            #outside the 0-255 bounds.
            else:
                    input("\nInvalid choice, press any key to continue.")
        except ValueError:
            input("\nInvalid choice, press any key to continue.")
    return json_settings_dictionary


def set_page_numbers_font_color(json_settings_key, json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name):

    global is_in_sub_submenu
    is_in_sub_submenu = True

    while is_in_sub_submenu:
        try:
            #The "clear_screen()" function will clear the CLI screen
            #using the appropriate command depending on the operating system.
            clear_screen()

            print("=== Set the Page Numbers Font RGB or Hex Code Color ===\n\n")

            #The function "get_terminal_dimensions()" will return the number of columns 
            #and rows in the console, to allow to properly format the text and dividers.
            columns, lines = get_terminal_dimensions()

            print(f"Current Setting: {json_settings_dictionary[json_settings_key]} | Default: {json_default_settings_dictionary[json_settings_key]}.\n")

            textwrapped_instructions_string = textwrap.fill(page_numbers_text_color_rgb_tuple_string_comment_string, width=columns)
            textwrapped_input_string = textwrap.fill("Enter the color (RGB values or hex code), or select one of the above options:", width=columns)

            print(textwrapped_instructions_string + " ")
            print(f"\n[r] Reset to the Default Setting\n[b] Braille Notebook Pages PDF Settings Menu\n[m] Main Menu\n[q] Quit\n")
            choice = input(textwrapped_input_string + " ").strip().lower()

            if choice == "":
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("").
                continue
            elif choice == "m":
                #The function "back_to_main_menu_function()"
                #will set the Boolean flags "is_in_submenu" and 
                #"is_in_sub_submenu" to "False", which will break the submenu
                #"while" loops and return to the main menu.
                back_to_main_menu_function(json_settings_dictionary)
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("m").
                continue
            elif choice == "b":
                is_in_sub_submenu = False
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("b").
                continue
            elif choice == "r":
                #The "reset_to_default_setting()" function will reset the setting to its default value
                #found while accessing the value of the "json_default_settings_dictionary" dictionary 
                #with the key "setting_label_key". 
                #The "True" return value (if used) will break the submenu
                #loop and allow to return to the main menu or
                #the nested menu.
                json_settings_dictionary = reset_to_default_setting(json_settings_key, json_settings_dictionary, 
                    json_default_settings_dictionary, json_settings_file_path_name)
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("r").
                continue
            elif choice == "q":
                quit_function()
            user_input = choice.strip()

            #The function "get_rgb_tuple_from_string()" will extract the R, G and B 
            #channel values from a comma-separated string of digits and return the 
            #tuple of RGB values if all of these values were comprised within the 
            #bounds of 0-255, inclusively, or "False" otherwise. If there were 
            #no regex matches for such a sequence to begin with, "None" will be returned.
            rgb_tuple = get_rgb_tuple_from_string(user_input)
            if rgb_tuple:
                rgb_tuple_string = f"rgb{str(rgb_tuple)}"
                json_settings_dictionary[json_settings_key] = rgb_tuple_string
                #The function "atomic_save()" will create a temporary JSON file with the updated changes.
                #If the files is created successfully, then the files will be swapped. If a problem is 
                #encountered, the temp file will be unlinked and an error log will be reported.
                atomic_save(json_settings_dictionary, json_settings_file_path_name)
            #The function "get_rgb_tuple_from_string()" will extract the R, G and B 
            #channel values from a comma-separated string of digits and return the 
            #tuple of RGB values if all of these values were comprised within the 
            #bounds of 0-255, inclusively, or "False" otherwise. If there were 
            #no regex matches for such a sequence to begin with, "None" will be returned.
            elif rgb_tuple == None:
                #The function "hex_2_rgba_tuple()" extracts a 
                #color Hex code from a string argument and returns 
                #the corresponding RGBA tuple, where an A channel 
                #value of 255 (fully opaque) being included if there 
                #was no transparency information in the hex code string.
                rgba_tuple = hex_2_rgb_tuple(user_input)
                if rgba_tuple:
                    #The function "get_rgb_tuple_from_string()" will extract the R, G and B 
                    #channel values from a comma-separated string of digits and return the 
                    #tuple of RGB values if all of these values were comprised within the 
                    #bounds of 0-255, inclusively, or "False" otherwise. If there were 
                    #no regex matches for such a sequence to begin with, "None" will be returned.
                    
                    #Calling this function will check that the RGB channels are 
                    #in the bounds of 0-255.
                    rgb_tuple = get_rgb_tuple_from_string(str(rgba_tuple))
                    if rgb_tuple:
                        rgb_tuple_string = f"rgb{str(rgb_tuple)}"
                        #The value of the "Graph Line RGB or Hex Code Color"
                        #key of "json_settings_dictionary" is set to the value 
                        #of "rgb_tuple_string" and the changes are then saved.                    
                        json_settings_dictionary[json_settings_key] = rgb_tuple_string
                        #The function "atomic_save()" will create a temporary JSON file with the updated changes.
                        #If the files is created successfully, then the files will be swapped. If a problem is 
                        #encountered, the temp file will be unlinked and an error log will be reported.
                        atomic_save(json_settings_dictionary, json_settings_file_path_name)
                else:
                    input("\nInvalid choice, press any key to continue.")
            #If the return value from "get_rgb_tuple_from_string()" was "False",
            #Then it means that the user has provided a tuple with some values 
            #outside the 0-255 bounds.
            else:
                    input("\nInvalid choice, press any key to continue.")
        except ValueError:
            input("\nInvalid choice, press any key to continue.")
    return json_settings_dictionary
    
  
def set_page_number_font_size(json_settings_key, json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name):

    global is_in_sub_submenu
    is_in_sub_submenu = True

    while is_in_sub_submenu:
        try:
            #The "clear_screen()" function will clear the CLI screen
            #using the appropriate command depending on the operating system.
            clear_screen()

            print("=== Set the Page Numbers Font Size ===\n\n")

            #The function "get_terminal_dimensions()" will return the number of columns 
            #and rows in the console, to allow to properly format the text and dividers.
            columns, lines = get_terminal_dimensions()

            print(f"Current Setting: {json_settings_dictionary[json_settings_key]} | Default: {json_default_settings_dictionary[json_settings_key]}.\n")

            textwrapped_instructions_string = textwrap.fill(page_numbers_font_size_comment_string, width=columns)
            textwrapped_input_string = textwrap.fill("Enter the page numbers font size (integer above zero), or select one of the above options:", width=columns)

            print(textwrapped_instructions_string + " ")
            print(f"\n[r] Reset to the Default Setting\n[b] Braille Notebook Pages PDF Settings Menu\n[m] Main Menu\n[q] Quit\n")
            choice = input(textwrapped_input_string + " ").strip().lower()

            if choice == "":
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("").
                continue
            elif choice == "m":
                #The function "back_to_main_menu_function()"
                #will set the Boolean flags "is_in_submenu" and 
                #"is_in_sub_submenu" to "False", which will break the submenu
                #"while" loops and return to the main menu.
                back_to_main_menu_function(json_settings_dictionary)
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("m").
                continue
            elif choice == "b":
                is_in_sub_submenu = False
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("b").
                continue
            elif choice == "r":
                #The "reset_to_default_setting()" function will reset the setting to its default value
                #found while accessing the value of the "json_default_settings_dictionary" dictionary 
                #with the key "setting_label_key". 
                #The "True" return value (if used) will break the submenu
                #loop and allow to return to the main menu or
                #the nested menu.
                json_settings_dictionary = reset_to_default_setting(json_settings_key, json_settings_dictionary, 
                    json_default_settings_dictionary, json_settings_file_path_name)
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("r").
                continue
            elif choice == "q":
                quit_function()
            user_input = int(choice)
            if user_input > 0:
                #The "set_numeric_setting()" function will set the value of the setting found while accessing
                #the "json_settings_dictionary" dictionary with the key "setting_label_key" to the provided
                #value ("setting_value"). 
                json_settings_dictionary = set_numeric_setting(user_input, json_settings_key, json_settings_dictionary, 
                json_settings_file_path_name)
            else:
                input("\nInvalid choice, press any key to continue.") 
        except ValueError:
            input("\nInvalid choice, press any key to continue.")
    return json_settings_dictionary 
  
  
def set_pdf_document_jpeg_image_quality_percentage(json_settings_key, json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name):

    global is_in_sub_submenu
    is_in_sub_submenu = True

    while is_in_sub_submenu:
        try:
            #The "clear_screen()" function will clear the CLI screen
            #using the appropriate command depending on the operating system.
            clear_screen()

            print("=== Set the PDF Document JPEG Image Quality Percentage ===\n\n")

            #The function "get_terminal_dimensions()" will return the number of columns 
            #and rows in the console, to allow to properly format the text and dividers.
            columns, lines = get_terminal_dimensions()

            print(f"Current Setting: {json_settings_dictionary[json_settings_key]} | Default: {json_default_settings_dictionary[json_settings_key]}.\n")

            textwrapped_instructions_string = textwrap.fill(pdf_quality_percentage_comment_string, width=columns)
            textwrapped_input_string = textwrap.fill("Enter the quality percentage (integer between 1 and 100), or select one of the above options:", width=columns)

            print(textwrapped_instructions_string + " ")
            print(f"\n[r] Reset to the Default Setting\n[b] Braille Notebook Pages PDF Settings Menu\n[m] Main Menu\n[q] Quit\n")
            choice = input(textwrapped_input_string + " ").strip().lower()

            if choice == "":
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("").
                continue
            elif choice == "m":
                #The function "back_to_main_menu_function()"
                #will set the Boolean flags "is_in_submenu" and 
                #"is_in_sub_submenu" to "False", which will break the submenu
                #"while" loops and return to the main menu.
                back_to_main_menu_function(json_settings_dictionary)
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("m").
                continue
            elif choice == "b":
                is_in_sub_submenu = False
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("b").
                continue
            elif choice == "r":
                #The "reset_to_default_setting()" function will reset the setting to its default value
                #found while accessing the value of the "json_default_settings_dictionary" dictionary 
                #with the key "setting_label_key". 
                #The "True" return value (if used) will break the submenu
                #loop and allow to return to the main menu or
                #the nested menu.
                json_settings_dictionary = reset_to_default_setting(json_settings_key, json_settings_dictionary, 
                    json_default_settings_dictionary, json_settings_file_path_name)
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("r").
                continue
            elif choice == "q":
                quit_function()
            user_input = int(choice)
            if user_input > 0 and user_input <= 100:
                #The "set_numeric_setting()" function will set the value of the setting found while accessing
                #the "json_settings_dictionary" dictionary with the key "setting_label_key" to the provided
                #value ("setting_value"). 
                json_settings_dictionary = set_numeric_setting(user_input, json_settings_key, json_settings_dictionary, 
                json_settings_file_path_name)
            else:
                input("\nInvalid choice, press any key to continue.") 
        except ValueError:
            input("\nInvalid choice, press any key to continue.")
    return json_settings_dictionary  
    

#The "braille_notebook_pages_PDF_settings_menu()" function will run a "while is_in_submenu"
#loop that will allow the user to navigate the menu, and the loop will 
#be broken out of when they select the "Quit" option.
def braille_notebook_pages_PDF_settings_menu(json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name):

    global is_in_submenu
    is_in_submenu = True

    while is_in_submenu:
        #The "clear_screen()" function will clear the CLI screen
        #using the appropriate command depending on the operating system.
        clear_screen()

        #The function "get_terminal_dimensions()" will return the number of columns 
        #and rows in the console, to allow to properly format the text and dividers.
        columns, lines = get_terminal_dimensions()

        textwrapped_toggle_string_page_numbers_mode = textwrap.fill(do_write_page_numbers_comment_string, width=columns)

        if (json_settings_dictionary["Print Page Numbers Mode"]):
            page_numbers_mode_state = "ON"
        else:
            page_numbers_mode_state = "OFF"
            
        textwrapped_toggle_string_duplex_mode = textwrap.fill(generate_notebook_pages_in_duplex_mode_comment_string, width=columns)

        if (json_settings_dictionary["Generate Notebook Pages in Duplex Mode"]):
            duplex_mode_state = "ON"
        else:
            duplex_mode_state = "OFF"

        braille_notebook_pages_PDF_settings_menu_actions_dict = {
        "1": [f"Total Number of Notebook Pages to Generate ({json_settings_dictionary["Total Number of Notebook Pages to Generate"]})", set_total_number_of_notebook_pages_to_generate, ("Total Number of Notebook Pages to Generate", json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name)],
        "2": [f"Notebook Starting Page Number ({json_settings_dictionary["Notebook Starting Page Number"]})", set_notebook_starting_page_number, ("Notebook Starting Page Number", json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name)],
        "3": [f"A4 or US Letter Format Selection ({json_settings_dictionary["A4 or US Letter Format Selection"]})", set_a4_or_us_letter_format, ("A4 or US Letter Format Selection", json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name)],
        "4": [f"Braille Cell Line Pixel Width ({json_settings_dictionary["Braille Cell Line Pixel Width"]})", set_braille_cell_line_pixel_width, ("Braille Cell Line Pixel Width", json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name)], 
        "5": [f"Braille Cell Line Color ({json_settings_dictionary["Braille Cell Line RGB or Hex Code Color"]})", set_braille_cell_line_color, ("Braille Cell Line RGB or Hex Code Color", json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name)],
        "6": [f"Page Numbers Font Color ({json_settings_dictionary["Page Numbers Font RGB or Hex Code Color"]})", set_page_numbers_font_color, ("Page Numbers Font RGB or Hex Code Color", json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name)],
        "7": [f"Page Numbers Font Size ({json_settings_dictionary["Page Numbers Font Size"]})", set_page_number_font_size, ("Page Numbers Font Size", json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name)],
        "8": [f"PDF Document JPEG Image Quality Percentage ({json_settings_dictionary["PDF Document JPEG Image Quality Percentage"]})", set_pdf_document_jpeg_image_quality_percentage, ("PDF Document JPEG Image Quality Percentage", json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name)],
        "p": ["Toggle Print Page Numbers Mode On/Off", toggle_boolean_setting, ("Print Page Numbers Mode", json_settings_dictionary, json_settings_file_path_name)],
        "d": ["Toggle Generate Notebook Pages in Duplex Mode On/Off", toggle_boolean_setting, ("Generate Notebook Pages in Duplex Mode", json_settings_dictionary, json_settings_file_path_name)],
        "m": ["Main Menu", back_to_main_menu_function, (json_settings_dictionary,)],
        "q": ["Quit", quit_function, ()]}

        #The function "textwrap_action_strings_in_menu_action_dict()", which takes in 
        #a menu action dictionary comprised of one character keys and values made up
        #of a three-member tuple (action string, function, function arguments).
        #The action strings ("value[0]") will be textwrapped and the modified
        #dictionary will be returned.
        braille_notebook_pages_PDF_settings_menu_actions_dict = textwrap_action_strings_in_menu_action_dict(braille_notebook_pages_PDF_settings_menu_actions_dict)

        print("=== Braille Notebook Pages PDF Settings Menu ===\n\n")

        #The function "get_terminal_dimensions()" will return the number of columns 
        #and rows in the console, to allow to properly format the text and dividers.
        columns, lines = get_terminal_dimensions()

        print(f"Print page numbers mode is currently turned {page_numbers_mode_state}{" (Default value)" * (json_settings_dictionary["Print Page Numbers Mode"])}.\n")

        print(textwrapped_toggle_string_page_numbers_mode + "\n")
        
        print(f"Generate notebook pages in duplex mode is currently turned {duplex_mode_state}{" (Default value)" * (json_settings_dictionary["Generate Notebook Pages in Duplex Mode"])}.\n")

        print(textwrapped_toggle_string_duplex_mode + "\n")

        print(textwrap.fill("This menu will allow you to specify the settings for the layout of your Braille notebook pages. Further details are available in the submenu options, or in the 'README.txt' file.", width=columns) + "\n")

        #The function "run_menu" will retrieve and call the function
        #at the appropriate choice key in the "menu_actions_dict"
        json_settings_dictionary = run_menu(braille_notebook_pages_PDF_settings_menu_actions_dict, json_settings_dictionary)
    return json_settings_dictionary 
    

#The "reset_all_settings()" function will set the value "json_settings_dictionary"
#to that of "json_default_settings_dictionary" and save the changes to the JSON file.
def reset_all_settings(json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name):

    global is_in_submenu
    is_in_submenu = True

    while is_in_submenu:

        #The "clear_screen()" function will clear the CLI screen
        #using the appropriate command depending on the operating system.
        clear_screen()

        print("=== Reset All Settings ===\n\n")

        #The function "get_terminal_dimensions()" will return the number of columns 
        #and rows in the console, to allow to properly format the text and dividers.
        columns, lines = get_terminal_dimensions()
        textwrapped_input_string = textwrap.fill("Are you sure you want to reset all of the settings? Enter (y/n), or select one of the above options: ", width=columns)

        print(f"[m] Main Menu\n[q] Quit\n")

        choice = input(textwrapped_input_string + " ").strip().lower()
        if choice in ["", "n"]:
            #A continue needs to be used, as we don't want 
            #the code below the "elif" statements to run,
            #which would cause a ValueError on int("").
            continue
        elif choice == "m":
            #The function "back_to_main_menu_function()"
            #will set the Boolean flags "is_in_submenu" and 
            #"is_in_sub_submenu" to "False", which will break the submenu
            #"while" loops and return to the main menu.
            return json_settings_dictionary
        elif choice == "q":
            quit_function()
        elif choice == "y":           
            #A deep copy (since it contains a list of deleted pages) of 
            #"json_default_settings_dictionary" is made so as to avoid having
            #both "json_settings_dictionary" and "json_default_settings_dictionary"
            #pointing to the same address.
            json_settings_dictionary = deepcopy(json_default_settings_dictionary)
            #The function "atomic_save()" will create a temporary JSON file with the updated changes.
            #If the files is created successfully, then the files will be swapped. If a problem is 
            #encountered, the temp file will be unlinked and an error log will be reported.
            atomic_save(json_settings_dictionary, json_settings_file_path_name)
            print("\nAll settings have successfully been reset to their default values.")
            input("\nPress any key continue.")
        else:
            input("\nInvalid choice, press any key to continue.")
    return json_settings_dictionary   

#The "main_menu()" function will run a "while True"
#loop that will allow the user to navigate the menu, and the
#loop will be broken out of when they select the "Quit" option,
#or when they press Ctrl+C (SIGINT, Signal Interrupt).
def main_menu(json_settings_dictionary, json_default_settings_dictionary, cwd, json_settings_file_path_name):

    while True:
        #The "clear_screen()" function will clear the CLI screen
        #using the appropriate command depending on the operating system.
        clear_screen()

        menu_actions_dict = {
        "1": ["Perform OCR on Scans with Current Settings", perform_ocr_on_scans, (json_settings_dictionary, json_default_settings_dictionary)],
        "2": ["Generate Braille Notebook Pages PDF With Current Settings", generate_grid_pdf, (json_settings_dictionary, json_default_settings_dictionary)],
        "3": ["Scan Processing Settings Menu (Settings that help the code locate the squares and detect the colors)", scan_processing_settings_menu, (json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name)],
        "4": ["Braille Notebook Pages PDF Settings Menu", braille_notebook_pages_PDF_settings_menu, (json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name)],
        "r": ["Reset Defaults", reset_all_settings, (json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name)],
        "q": ["Quit", quit_function, ()]}

        #The function "textwrap_action_strings_in_menu_action_dict()", which takes in 
        #a menu action dictionary comprised of one character keys and values made up
        #of a three-member tuple (action string, function, function arguments).
        #The action strings ("value[0]") will be textwrapped and the modified
        #dictionary will be returned.
        menu_actions_dict = textwrap_action_strings_in_menu_action_dict(menu_actions_dict)

        print("  BrailleReader")
        print("=== Main Menu ===\n\n")

        #The function "run_menu" will retrieve and call the function
        #at the appropriate choice key in the "menu_actions_dict"
        json_settings_dictionary = run_menu(menu_actions_dict, json_settings_dictionary)

#The "load_json_file()" function will create a JSON file if 
#one isn't already there or of it is not properly formed.
def load_json_file(json_file_path_name, json_default_dictionary):
    need_to_generate_new_json_file = False
    if os.path.isfile(json_file_path_name):
        #A try-except statement is used in case
        #the JSON file is malformed or empty,
        #in which case the Boolean variable
        #"need_to_generate_new_json_file" will
        #be set to "True" and the "if" statement
        #below this one would run.
        try:
            #The "utf-8-sig" encoding handles files with or without a BOM automatically
            with open(json_file_path_name, "r", encoding="utf-8-sig") as f:
                json_dictionary = json.load(f)
        except json.JSONDecodeError:
            need_to_generate_new_json_file = True
    else:
        need_to_generate_new_json_file = True

    if need_to_generate_new_json_file:
        
        #A deep copy (since it contains a list of deleted pages) of 
        #"json_default_dictionary" is made so as to avoid having
        #both "json_dictionary" and "json_default_dictionary"
        #pointing to the same address.
        json_dictionary = deepcopy(json_default_dictionary)

        #Create a low-level file descriptor (used for atomic saves)
        #The two access flags "os.O_RDWR" and "os.O_CREAT" allow for the file to be 
        #read and written to and created if it doesn't already exist, respectively.
        file_descriptor = os.open(json_file_path_name, os.O_RDWR | os.O_CREAT)
        with os.fdopen(file_descriptor, "w+", encoding="utf-8") as f:
            #Write the default values found in "json_settings_dictionary" in the empty JSON file, 
            #with four space indentations to make it more human-readable.
            #The "ensure_ascii" argument needs to be set to "False" to 
            #avoid having the accented characters (diacritics) escaped.
            json.dump(json_dictionary, f, indent=4, ensure_ascii=False)
            #Ensure the data is flushed to hardware.
            f.flush()
            #"os.fsync(f.fileno())" is required to force the OS to physically commit
            #every bit of information to the hardware storage right now, preventing 
            #a situation where an empty file might be created if the computer crashed
            #before the OS finished waiting before committing the file to memory. 
            os.fsync(f.fileno())
            
    return json_dictionary    

#The function "create_default_json_files()" will load the JSON data from file
#and store them in the "json_settings_dictionary", or initialize the
#dictionary based on the values of "json_default_settings_dictionary".
#The same will be done for the language JSON dictionary.
def create_default_json_files(json_settings_file_path_name): 

    json_default_settings_dictionary = {
        #SCAN PROCESSING SETTINGS
        "_comment_1" : dpi_setting_comment_string,
        "Scan Resolution in DPI" : 200,

        "_comment_2" : number_of_standard_deviations_for_detecting_dots_comment_string,
        "Braille Dot Detection Multiplier" : 20.0,

        "_comment_3" : brightness_level_comment_string,
        "Brightness Level" : 20,

        "_comment_4" : contrast_level_comment_string,
        "Contrast Level" : 1.0,

        "_comment_5" : paper_color_filter_threshold_comment_string,
        "Paper Color Filter Threshold" : 255,
        
        "_comment_6" : ocr_output_file_format_comment_string,
        "OCR Output File Format" : "RTF",
        
        "_comment_7" : auto_collate_mode_comment_string,
        "Auto Collate Mode" : False,
        
        "_comment_8" : current_braille_mode_comment_string,
        "Current Braille Mode" : grade_I_braille_mode_string,
        
        #BLANK BRAILLE CELL PDF DOCUMENT SETTINGS
        "_comment_9" : current_US_Letter_or_A4_format_string_comment_string,
        "A4 or US Letter Format Selection": "US Letter",

        "_comment_10" : braille_cell_line_pixel_width_comment_string,
        "Braille Cell Line Pixel Width" : 3,

        "_comment_11" : braille_cell_line_color_rgb_tuple_string_comment_string,
        "Braille Cell Line RGB or Hex Code Color" : "rgb(225, 225, 225)",

        "_comment_12" : do_write_page_numbers_comment_string,
        "Print Page Numbers Mode" : True,

        "_comment_13" : page_numbers_text_color_rgb_tuple_string_comment_string,
         "Page Numbers Font RGB or Hex Code Color" : "rgb(125, 125, 125)",

        "_comment_14" : page_numbers_font_size_comment_string,
         "Page Numbers Font Size" : 60,

        "_comment_15" : number_of_pages_comment_string,
        "Total Number of Notebook Pages to Generate" : 100,
        
        "_comment_16" : starting_page_number_comment_string,
        "Notebook Starting Page Number" : 1,
        
        "_comment_17" : generate_notebook_pages_in_duplex_mode_comment_string,
        "Generate Notebook Pages in Duplex Mode": True,
        
        "_comment_18" : pdf_quality_percentage_comment_string,
        "PDF Document JPEG Image Quality Percentage": 75,
    }

    #The "load_json_file()" function will create a JSON file if 
    #one isn't already there or of it is not properly formed.
    json_settings_dictionary = load_json_file(json_settings_file_path_name, json_default_settings_dictionary)

    return json_default_settings_dictionary, json_settings_dictionary
   
#The "main()" function will initialize the path variables and the "json_settings_dictionary" and 
#"json_default_settings_dictionary" dictionaries by calling the "create_default_json_files()" function.
#It will then initiate the main menu loop by calling the "main_menu()" function.
def main():
    #Register the Signal Interrupt (SIGINT) handler that will
    #call the "signal_interrupt_signal_handler()" function 
    #when the user presses on CTRL + C to exit the app.

    #The function "signal_interrupt_signal_handler()" will call
    #"sys.exit(0)" to exit the program normally.
    signal.signal(signal.SIGINT, signal_interrupt_signal_handler)

    cwd = os.getcwd()

    json_settings_file_path_name = os.path.join(cwd, "settings.json")

    #The function "create_default_json_files()" will load the JSON data from file
    #and store them in the "json_settings_dictionary", or initialize the
    #dictionary based on the values of "json_default_settings_dictionary".
    #The same will be done for the language JSON dictionary.
    json_default_settings_dictionary, json_settings_dictionary = create_default_json_files(json_settings_file_path_name)

    #The function "get_user_settings()" will retrieve the current settings from the 
    #"json_settings_dictionary" and store them into some variables that will be returned.
    #If any of these values are invalid, the default setting found in the dictionary 
    #"json_default_settings_dictionary" will be used instead.
    
    for braille_mode in [grade_I_braille_mode_string, extended_grade_I_braille_mode_string, coding_braille_mode_string]:
        #The function "get_braille_json_data()" will create a Braille JSON
        #file corresponding to the current Braille mode if it is absent from 
        #the root folder, and open it to retrieve the Braille JSON dictionary 
        #and language string that is the key to the nested JSON dictionary 
        #containing the formatting and Braille character list data.
        braille_json_dictionary, _ = get_braille_json_data(braille_mode)

    #The "main_menu()" function will run a "while True"
    #loop that will allow the user to navigate the menu, and the
    #loop will be broken out of when they select the "Quit" option,
    #or when they press Ctrl+C (SIGINT, Signal Interrupt).
    main_menu(json_settings_dictionary, json_default_settings_dictionary, cwd, json_settings_file_path_name)


if __name__ == '__main__':

    try:
        
        README_STRING = r'''=========================================================================================================
README
=========================================================================================================
BrailleReader is a tool allowing you to perform Optical Character Recognition (OCR) of scanned Braille 
text written with a pen or pencil on special pages in JPEG format. A neat feature of this app is that 
you include Rich Text Formatting (RTF) commands to include formatting information such as italics, bold, 
underline, caps and smallcaps. You may also include RTF commands for line, paragraph, page and section 
breaks. This turns a sheet of paper in your very own analog word processor (thanks to RTF)!

=========================================================================================================
GENERAL INFORMATION
=========================================================================================================
For best results, the Braille text should be written with nice dark dots (for example with a 0.7 mm HB
mechanical pencil leads) and scanned at a minimal resolution of 200 dpi (in grayscale mode to save space, 
as the scans are only processed in grayscale mode). 

The Braille characters making up a word may span multiple lines, with the first characters of the next 
line being automatically stitched to those of the previous line by the code. **It will then be very  important 
to include a space as the first character of a line of the notebook pages if your previous word ended on 
the last cell of the previous line**. Also, should a word end on the very last cell of a page, you would 
need to include an empty cell as the first cell of the next page, so that there might be a space between
these two words in the final text.

The code also automatically converts any sequences of two or more spaces to a single space in the 
final text (e.g., 'An   example' would lead to 'An example').

BrailleReader detects Braille dots drawn in any of the six square subcells of every Braille cell on 
the blank notebook pages, which may be generated from the option (2) of the Main Menu. To do that,
you must first scan an empty notebook page (it doesn't matter if it is an odd or even page, as long 
as it was printed using the same settings as the remaining pages of your notebook, so that we are 
comparing apples to apples in terms of the darkness of the Braille cell lines and scan resolution). 
The code will then determine the average grayscale value (a value between 0 (black) and 255 (white)) 
of all the subcells found on the page. It helps to keep the fairly light default line color of the 
Braille cells, such that your Braille dots stand out nicely against them. This way, when you draw a 
dot in a subcell, it will bring the average grayscale value of that subcell to a much lower (darker) 
value, and will be more likely to be detected as a dot by the code.

You may tune the grayscale threshold below which a subcell is deemed to contain a Braille dot by 
changing the value of the 'Braille Dot Detection Multiplier' in the option (2) of the Scans Processing
Settings Menu (option (3) of the Main Menu). This multiplier represents how many standard deviations 
of the distribution of blank subcell grayscale values will be subtracted from the average grayscale 
value. A larger positive value of the multiplier will select for darker subcells in order for them 
to be selected as Braille dots. However, selecting too large a value will result in some Braille 
dots to fail to be detected, as they are too light to meet the cutoff threshold. You may need to 
play a little bit with that depending on the darkness of your lines and Braille dots. Again, it 
helps to have nice dark Braille dots and fairly faint lines, such that the dots stand out more.

When using 0.7 mm HB mechanical pencil leads to write Braille dots with the default Braille cell 
line color of rgb(225, 225, 225), a 'Braille Dot Detection Multiplier' setting of around 20
gave me good OCR accuracy for pages scanned at 200 dpi with a normal scanner lightness setting.
Also, the default BrailleReader brightness setting of 20 allowed to bleach out smudges on the 
page from erasing pencil marks. 

You will need to place the blank notebook page scan in the 'Blank Braille Cell Grid Scan' subfolder 
of the 'Scans' folder, and place your Braille scans within the 'Scans' folder before performing OCR.

Also, you may include a True Type Font ('.ttf') file in the 'Page Numbers Font TTF file' subfolder
of the root folder in order to use a different font for the page numbers than the default font.

When the code runs, it will perform segmentation (it determines the location of the Braille cells based 
on the location of the black squares at the top corners of the notebook pages. The code will create 
JPEG images within the 'JPEG images with rectangles' subfolder in the 'Scans' folder to allow
you to visualize the segmentation results. The green rectangles show the location of the detected
Braille cells, while the red squares are drawn where the code has located the black squares. The
blue rectangles show where the code was looking for the black squares, so it **is very important that 
you do not write anything within the blue rectangle area, as it could interfere with segmentation**.

While the code automatically corrects slight page tilts, you may need to rescan your page if the 
tilt was too significant for the code to handle it. The code automatically crops the outer edges of 
the page when rotating the pages so that it doesn't interfere with the detection of the black squares. 
The area that was cropped out is shown on the segmentation results images as a light gray shaded area. 
Should this area result in loss of meaningful information for you, you might prefer to scale down the 
notebook pages when printing (no smaller than 95% of the initial scale though, as the black squares 
would then be located partially below the blue rectangles mentioned above) in order to increase the 
size of the margins in the scaled down page.

=========================================================================================================
SCANNING THE BRAILLE PAGES
=========================================================================================================
When scanning in **duplex mode** (two-sided scans) or scanning pages that have writing only on one side, 
no special measures need to be taken with respect to the JPEG file names, as long as they all share the 
same base file name and only differ by the numbered suffix that will be added by the scanner 
(e.g., 'my_text.jpg', 'my_text0001.jpg', etc.).

However, when scanning pages on which you have written on both sides in **simplex mode** (one-sided scans),
first scan the right-hand pages by specifying a file name that doesn't start with 'back' (more on that in 
a bit). **Once the odd pages are scanned**, you would simply **recover the stack of pages without reordering
it and scan the reverse pages with the same file name, but now preceded by 'back_'**. The code will 
automatically collate the left- and right-hand pages in the right order when performing OCR predictions, 
so you can just scan the recovered stack of pages as-is without reordering it. You will then need to 
set the 'Auto Collate Mode' ON by pressing press 't' key while in the 'Scan Processing Settings Menu'.

For example, your first scanned right-hand page file name would be 'my_text-.jpg' and your first scanned
left-hand page (the back side of the last odd page) file name would be 'back_my_text-.jpg'.

=========================================================================================================
WHAT TO DO IN CASE OF POOR OCR ACCURACY
=========================================================================================================
If you observe a lot of gibberish on your RTF or TXT file containing the OCR results, you should check
a few things:

1- Check the segmentation results (green rectangles in the JPEG files created in the 'JPEG images with rectangles'
subfolder of the 'Scans' folder). You might need to rescan a page if it wasn't segmented properly.
2- It might seem a little excessive, however I have encountered printer problems whereby the page was 
near-perfectly straight at the top of the page and then rather tilted in the bottom of the page, meaning 
that the page printed unevenly (it became tilted in the middle of printing). The code locates the page 
tilt based on the black squares in the top corners of the pages. If the page tilt changes mid-printing 
for any reason, then the code cannot possibly deal with that, as there are two or more different tilts 
on the page. A solution would be to scan a stack of empty Braille cell grids and make sure that the 
segmentation results are good for each and every one of the pages by making sure that the green rectangles
line up with the cells at the top, bottom, left and right cells of every page before writing anything on them. 
That way, you would be positive that the pages are in a useable state before investing considerable time 
writing on them. You might want to set the BrailleReader 'Brightness' setting to zero when checking your 
blank notebook page segmentation, so that you could easily see the empty Braille cell lines. 
3- Try to increase the value of 'Braille Dot Detection Multiplier'. If the value of 'Braille Dot Detection Multiplier'
is too low, then you will see false positives (i.e., some subcells that really do not contain any Braille dots 
will meet the threshold for dot detection, as any slight smudge on the page could fall below it). Do not overdo it,
however, as you do not want the threshold to be so high that some of your dots are not picked up by the code.
4- Try to increase the brightness value to deal with smudges left over from erasing pencil marks on the page.

=========================================================================================================
BRAILLE JSON FILES
=========================================================================================================
Three Braille JSON files are automatically generated by the code should they be absent 
from the root folder of the application. These contain certain sequences of Braille 
characters used to identify RTF formatting commands and Braille typeform indicators, 
with the latter being only for Unified English Braille (UEB).

Here are the basic characters of the default Grade I Braille Mode:
[['⠁', 'a'], ['⠃', 'b'], ['⠉', 'c'], ['⠙', 'd'], ['⠑', 'e'], ['⠋', 'f'], ['⠛', 'g'], 
['⠓', 'h'], ['⠊', 'i'], ['⠚', 'j'], ['⠅', 'k'], ['⠇', 'l'], ['⠍', 'm'], ['⠝', 'n'], 
['⠕', 'o'], ['⠏', 'p'], ['⠟', 'q'], ['⠗', 'r'], ['⠎', 's'], ['⠞', 't'], ['⠥', 'u'], 
['⠧', 'v'], ['⠺', 'w'], ['⠭', 'x'], ['⠽', 'y'], ['⠵', 'z'], ['⠂', ','], ['⠲', '.'], 
['⠦', '?'], ['⠖', '!'], ['⠄', '’'], ['⠤', '-'], ['⠒', ':'], ['⠆', ';'], ['⠶', "'"], 
['⠶⠶', '"'], ['⠐⠠⠤', '—'], ['⠲⠲⠲', '…'], ['⠨⠣', '['], ['⠨⠜', ']'], ['⠈⠨⠣', '['], 
['⠈⠨⠜', ']'], ['⠠⠨⠣', '['], ['⠠⠨⠜', ']'], ['⠠⠐⠣', '('], ['⠠⠐⠜', ')'], ['⠐⠣', '('], 
['⠐⠜', ')'], ['⠸⠣', '{'], ['⠸⠜', '}'], ['⠠⠸⠣', '{'], ['⠠⠸⠜', '}'], ['⠈⠠⠹', '†'], 
['⠈⠠⠻', '‡'], ['⠐⠖', '+'], ['⠐⠤', '-'], ['⠐⠦', '✕'], ['⠐⠲', '⋅'], ['⠐⠌', '÷'], 
['⠈⠜', '>'], ['⠈⠣', '<'], ['⠐⠶', '='], ['⠈⠉', '¢'], ['⠈⠎', '$'], ['⠈⠑', '€'], 
['⠈⠇', '£'], ['⠨⠴', '%'], ['⠘⠚', '°'], ['⠸⠹', '#'], ['⠈⠯', '&'], ['⠘⠉', '©'], 
['⠘⠞', '™'], ['⠸⠲', '•'], ['⠈⠁', '@'], ['⠐⠔', '*'], ['⠠⠤', '—'], ['⠸⠌', '/'], 
['⠸⠡', r'\\'], ['⠠⠦', '‘'], ['⠠⠴', '’'], ['⠈⠔', '∼'], ['⠐⠂', '〃'], ['⠘⠦', '“'], 
['⠘⠴', '”'], ['⠘⠏', '¶'], ['⠘⠗', '®'], ['⠘⠎', '§'], ['⠨⠤', '_'], ['⠸⠦', '«'], 
['⠸⠴', '»'], ['⠈⠽', '¥'], ['⠘⠰⠖', '¡'], ['⠘⠰⠦', '¿'], ['⠨⠍', 'μ'], ['⠸⠖', '±']] 

The 'Current Braille Mode' setting of the option (7) of the Scan Processing Settings Menu, 
with possible values of 1 for Grade I Braille Mode, 2 for Extended Grade I Braille Mode or 
3 for Coding Braille Mode, will determine which correspondingly named Braille JSON file is 
used to transcribe the Braille into printed form.
The first ('Grade I Braille Mode') and second ('Extended Grade I Braille Mode') modes are for
writing normal text, with the latter including grade II characters that must all exclusively
be used as groupsigns, except for ['⠯', 'and'], ['⠿', 'for'], ['⠷', 'of'], ['⠮', 'the'],
['⠾', 'with'], which may be used both as groupsigns and wordsigns. The third mode ('Coding
Braille Mode') is for generating code files. You are free to modify these JSON files should
you be using another Braille version than Unified English Braille (UEB), and the code will let
you know should there be any ambiguities in your modified JSON files that need to be
addressed.

Here is a description of the Braille JSON file keys with their default values being parenthesized.
You may modify the JSON files, however the code relies on the JSON dictionary key labels 
(e.g., 'Line Break RTF Command in Braille') to extract the Braille string values corresponding 
to these keys. You must then only modify the values (e.g., "⠸⠡⠇⠔⠑['⠀']?" for the 
'Line Break RTF Command in Braille' JSON key mentioned above), while making sure that 
any new values are not found within other values of the JSON dictionary, with the exception 
of opening and closing character formatting RTF commands (more on that below). The reason 
for this is that the code changes the Braille RTF commands sequentially and you do not want 
one of these substitutions to happen in the middle of a different RTF command. For example, 
'⠸⠡⠃' ('\b') could also be found within a hypothetical RTF command '⠸⠡⠃⠕⠇⠙' ('\bold') 
that you would have included in the Braille JSON file for illustration purposes only, 
which would lead to '\b⠕⠇⠙' if the former were processed before the latter.

=========================================================================================================
AUTOMATIC TYPO REMOVAL
=========================================================================================================
'Typos Braille Designator' ('⠿⠿'): The sequence of Braille characters that will automatically be removed by the code.
Should you write Braille in ink, you could simply fill the typo with dots and include another full cell after it.

=========================================================================================================
NUMERIC CHARACTERS
=========================================================================================================
Any consecutive sequence of Braille characters between a-j and decimal points ('.' in English), 
thousandths separators (',' in English) or numeric fraction lines ('/'), of which sequence is 
preceded by a numeric mode indicator Braille character ('⠼') will be transcribed in numeric format.
For example, '⠼⠁⠃⠉⠂⠙⠑⠋⠲⠛⠓' would be transcribed to '123,456.78', and '⠼⠁⠌⠃' would be transcribed to '1/2'.

'Numeric Fraction Line' ('⠌', '/')
'Decimal Point Character' ('⠲', '.')
'Thousandths Separator Character' ('⠂', ',')

=========================================================================================================
UPPERCASE CHARACTERS (ALL LANGUAGES), UPPERCASE WORDS AND PASSAGES (ONLY IN UNIFIED ENGLISH BRAILLE (UEB))
=========================================================================================================
'Uppercase Prefix' ('⠠'): The uppercase prefix that may be used before a Braille letter in order to capitalize it, 
or before a word ('⠠⠠') to capitalize the entire word (or up to the capitalization terminator symbol ('⠠⠄'), 
or before a passage ('⠠⠠⠠') to capitalize every letter up to the capitalization terminator symbol.
The uppercase typeform indicators are mapped to the character style number 5 
in the RTF prolog ('{\*\cs5\additive\f0\caps \sbasedon3 Caps Character Style;}' by default).

Should you be using a Braille version other than Unified English Braille (UEB), you could possibly need 
to change the value of the key 'Uppercase Prefix' in the Braille JSON dictionaries.

=========================================================================================================
RTF CHARACTER FORMATTING COMMANDS IN BRAILLE (ALL LANGUAGES)
=========================================================================================================
The italics, bold, underline, caps and small caps opening and closing RTF commands 
give you another option to format your text. These work in any language, provided 
that you set the corresponding JSON dictionary values to unambiguous search queries,
and that the closing RTF commands end with the numeral zero ('⠼⠚') before any optional 
spaces (['⠀']?).

Italics Opening RTF Command: '\i', default Braille value of r"⠸⠡⠊['⠀']?", 
where ['⠀']? means the presence of zero or one empty Braille cell 
(**it should be noted that the '⠀' character is an empty Braille cell and not a space!**) 
Italics Closing RTF Command: '\i0', default Braille value of r"⠸⠡⠊⠼⠚['⠀']?"

Bold Opening RTF Command: '\b', default Braille value of r"⠸⠡⠃['⠀']?"
Bold Closing RTF Command: '\b0', default Braille value of r"⠸⠡⠃⠼⠚['⠀']?"

Underline Opening RTF Command: '\ul', default Braille value of r"⠸⠡⠥⠇['⠀']?"
Underline Closing RTF Command: '\ul0', default Braille value of r"⠸⠡⠥⠇⠼⠚['⠀']?"

Caps Opening RTF Command: '\caps', default Braille value of r"⠸⠡⠉⠁⠏⠎['⠀']?"
Caps Closing RTF Command: '\caps0', default Braille value of r"⠸⠡⠉⠁⠏⠎⠼⠚['⠀']?"

Small caps Opening RTF Command: '\scaps', default Braille value of r"⠸⠡⠎⠉⠁⠏⠎['⠀']?"
Small caps Closing RTF Command: '\scaps0', default Braille value of r"⠸⠡⠎⠉⠁⠏⠎⠼⠚['⠀']?"  

=========================================================================================================
A NOTE ON OPTIONAL SPACES FOLLOWING RTF COMMANDS
=========================================================================================================
RTF commands such as '\b ' include an optional space after them, which does not show up 
in the rendered RTF document when opened in a word processor. Therefore, should you want 
to include a space in your text after an RTF command, it will be important to include **two**
spaces after it. For example, the string that was transcribed from Braille: 'Some\b  Bold\b0 text'
would give the following result when rendered, where bold text is flanked by two asterisks 
in this text file: 'Some **Bold**text'. Notice the missing space between '**Bold**' and 'text' 
because only one space was included in the original text.

Of note, any text following a backslash '\' in the transcribed text that is not recognized as 
a valid RTF command will typically not be displayed in a word processor, although it will still 
be visible when opening the RTF file in a simple text editor like Notepad.

Also, there are no optional spaces after RTF escapes. If you were to manually escape a special character,
any spaces included after the RTF escapes would make their way into the final document (e.g., "\'a9 2027" 
would be displayed as '© 2027' in your word processor).

=========================================================================================================
TYPEFORM INDICATORS FOR ITALICS, BOLD, UNDERLINE AND SCRIPT (ONLY IN UNIFIED ENGLISH BRAILLE (UEB))
=========================================================================================================
The following typeform indicators are only valid for English Braille. Should you write with
another Braille version than Unified English Braille (UEB), you would either need to alter 
the JSON file and include your own typeform indicators, or use the opening and 
closing character formatting RTF commands described below.

The Braille typeform indicators for italicized symbols, words and passages are the following:
Symbol (the next character will be written in italics): '⠨⠆'
Word (the entire word, up to the next space or the italics terminator ('⠨⠄') will be in italics): '⠨⠂'
Passage (the entire passage, up to the next italics terminator will be in italics): '⠨⠶'
The italics typeform indicators are mapped to the character style number 4
in the RTF prolog ('{\*\cs4\additive\f0\i \sbasedon3 Italics Character Style;}' by default).

The same logic holds for the following Braille typeform indicators:

The bold typeform indicators are mapped to the character style number 6
in the RTF prolog ('{\*\cs6\additive\f0\b \sbasedon3 Bold Character Style;}' by default).

Bold Symbol: '⠘⠆'
Bold Word: '⠘⠂'
Bold Passage: '⠘⠶'
Bold Terminator (for Bold Words and Passages): '⠘⠄'

The underline typeform indicators are mapped to the character style number 7
in the RTF prolog ('{\*\cs7\additive\f0\ul \sbasedon3 Underline Character Style;}' by default).

Underline Symbol: '⠸⠆'
Underline Word: '⠸⠂'
Underline Passage: '⠸⠶'
Underline Terminator (for Underline Words and Passages): '⠸⠄'

The script typeform indicators are mapped to the character style number 8 
in the RTF prolog ('{\*\cs8\additive\f0\fs36\b Heading Character Style;}' by default).

Script Symbol: '⠈⠆'
Script Word: '⠈⠂'
Script Passage: '⠈⠶'
Script Terminator (for Script Words and Passages): '⠈⠄'

It should be noted that the superscript and subscript UEB typeform indicators are not 
supported by the code. You will need to use the Braille RTF commands for these character 
formatting elements (see the 'Other RTF Commands in Braille (All Languages)' section below).

=========================================================================================================
OTHER RTF COMMANDS IN BRAILLE (ALL LANGUAGES)
=========================================================================================================
Here is a list of other RTF commands with their default Braille values being parenthesized:

- 'Line Break RTF Command in Braille' ("⠸⠡⠇⠔⠑['⠀']?"): Insert a line break.

- 'Paragraph Break RTF Command in Braille' ("⠸⠡⠏⠜['⠀']?"): Insert a paragraph break. 
The code will automatically replace these with '\par\pard ' to reset the paragraph settings to their default values.

- 'Page Break RTF Command in Braille' ("⠸⠡⠏⠁⠛⠑['⠀']?"): Insert a page break.

- 'Section Break RTF Command in Braille' ("⠸⠡⠎⠃⠅⠏⠁⠛⠑['⠀']?"): Insert a section break that also starts a new page.

- 'Subscript RTF Command in Braille' ("⠸⠡⠎⠥⠃['⠀']?"): Subscript (e.g., 'You need to drink plenty of H{\sub 2}O'), 
where the curly brackets delimit the subscript command.

- 'Superscript RTF Command in Braille' ("⠸⠡⠎⠥⠏⠻['⠀']?"): Superscript (e.g., 'This is the 1{\super st} time that I use RTF commands!').

- 'Tab RTF Command in Braille' ("⠸⠡⠞⠁⠃['⠀']?"): Insert a tab.

- 'Left Alignment RTF Command in Braille' ("⠸⠡⠟⠇['⠀']?"): Left alignment for this paragraph. 
Simply add the Braille form of '\ql ' after '\par' (e.g., '\par\ql Your Left-Aligned Paragraph').

- 'Right Alignment RTF Command in Braille' ("⠸⠡⠟⠗['⠀']?"): Right alignment for this paragraph. 
Simply add the Braille form of '\qr ' after '\par' (e.g., '\par\qr Your Right-Aligned Paragraph').

- 'Centered Alignment RTF Command in Braille' ("⠸⠡⠟⠉['⠀']?"): Center alignment for this paragraph. 
Simply add the Braille form of '\qc ' after '\par' (e.g., '\par\qc Your Center Aligned Paragraph').

- 'Justified Alignment RTF Command in Braille' ("⠸⠡⠟⠚['⠀']?"): Justified alignment for this paragraph. 
Simply add the Braille form of '\qj ' after '\par' (e.g., '\par\qj Your Justified Paragraph').

- 'Do Not Split This Paragraph RTF Command in Braille' ("⠸⠡⠅⠑⠑⠏⠝['⠀']?"): Do not split this paragraph 
from the next one on different pages, if possible. This is particularly useful for heading paragraphs, 
so that they would appear on the same page as the following paragraph. For example: 
'\par\qc\keepn Heading\par Next paragraph on the same page as the heading'.

=========================================================================================================
PROLOG FILE
=========================================================================================================
BrailleReader automatically applies character styles to any Braille character formatting RTF commands or 
typeform indicators used to format the text in italics, bold, underline, caps and smallcaps. To do this, 
it extracts the character style information from the 'rtf_prolog.txt' file that is procedurally generated 
by the code should it be absent from the root folder. 

Here are the different parts making up the RTF prolog text 
(Please refer to the following excellent reference on RTF, 'RTF Pocket Guide',
by Sean M. Burke, published by O'Reilly in 2003 for more details):
1- '{\rtf1' (required) : indicates that the RTF document is in the version 1, 
which is the only ever released version.
2- '\ansi' (required) : describes the character set for the RTF file.
3- '\deff0' (required) : sets the default font as the font number zero in the font table (f0).
4- '\fonttbl' (required) : lists all of the fonts used in the document. 
Each separate font entry must end with a semicolon before the closing curly bracket.
5- '\stylesheet' (required) : lists all of the character ('\csN') and paragraph ('\sN') styles,
with 'N' representing the style number.

When modifying the character styles ('\csN', where N is the index of the character style) 
of the RTF prolog text file 'rtf_prolog.txt', it is important to keep them numbered as such:
\cs4: Italics Character Style
\cs5: Caps Character Style
\cs6: Bold Character Style
\cs7: Underline Character Style
\cs8: Script Braille Formatting Indicator Character Style
\cs9: Smallcaps Character Style

Also, you must avoid including spaces between any formatting commands and you need to include 
a space after your last formatting command, as in the following example:
{\*\cs4\additive\f0\fs{default_body_font_size_half_points}\i \sbasedon3 Italics Character Style;}

The reason for this is that the code procedurally extracts all of the formatting information 
from these styles when applying character style information.

Importantly, make sure to only indent the prolog text with tabs '\t' and not with spaces, 
as any spaces in the indentations will be retained at the very start of your document.

=========================================================================================================
FURTHER READING
=========================================================================================================
- Excellent and very clear reference book on RTF: 
'RTF Pocket Guide', by Sean M. Burke, published by O'Reilly in 2003.

- Comprehensive explanation of Grade I and Grade II Unified English Braille: 
The Rules of Unified English Braille, Third Edition published by the International Council on English Braille (ICEB) in 2024.
=========================================================================================================

...And that's it! You can now scribble away on your Braille notebook cells and get polished documents in the end! Happy writing!'''


        LICENSE_STRING = r"""Copyright (c) 2026 The BrailleReader Author

GNU AFFERO GENERAL PUBLIC LICENSE
                       Version 3, 19 November 2007

 Copyright (C) 2007 Free Software Foundation, Inc. <https://fsf.org/>
 Everyone is permitted to copy and distribute verbatim copies
 of this license document, but changing it is not allowed.

                            Preamble

  The GNU Affero General Public License is a free, copyleft license for
software and other kinds of works, specifically designed to ensure
cooperation with the community in the case of network server software.

  The licenses for most software and other practical works are designed
to take away your freedom to share and change the works.  By contrast,
our General Public Licenses are intended to guarantee your freedom to
share and change all versions of a program--to make sure it remains free
software for all its users.

  When we speak of free software, we are referring to freedom, not
price.  Our General Public Licenses are designed to make sure that you
have the freedom to distribute copies of free software (and charge for
them if you wish), that you receive source code or can get it if you
want it, that you can change the software or use pieces of it in new
free programs, and that you know you can do these things.

  Developers that use our General Public Licenses protect your rights
with two steps: (1) assert copyright on the software, and (2) offer
you this License which gives you legal permission to copy, distribute
and/or modify the software.

  A secondary benefit of defending all users' freedom is that
improvements made in alternate versions of the program, if they
receive widespread use, become available for other developers to
incorporate.  Many developers of free software are heartened and
encouraged by the resulting cooperation.  However, in the case of
software used on network servers, this result may fail to come about.
The GNU General Public License permits making a modified version and
letting the public access it on a server without ever releasing its
source code to the public.

  The GNU Affero General Public License is designed specifically to
ensure that, in such cases, the modified source code becomes available
to the community.  It requires the operator of a network server to
provide the source code of the modified version running there to the
users of that server.  Therefore, public use of a modified version, on
a publicly accessible server, gives the public access to the source
code of the modified version.

  An older license, called the Affero General Public License and
published by Affero, was designed to accomplish similar goals.  This is
a different license, not a version of the Affero GPL, but Affero has
released a new version of the Affero GPL which permits relicensing under
this license.

  The precise terms and conditions for copying, distribution and
modification follow.

                       TERMS AND CONDITIONS

  0. Definitions.

  "This License" refers to version 3 of the GNU Affero General Public License.

  "Copyright" also means copyright-like laws that apply to other kinds of
works, such as semiconductor masks.

  "The Program" refers to any copyrightable work licensed under this
License.  Each licensee is addressed as "you".  "Licensees" and
"recipients" may be individuals or organizations.

  To "modify" a work means to copy from or adapt all or part of the work
in a fashion requiring copyright permission, other than the making of an
exact copy.  The resulting work is called a "modified version" of the
earlier work or a work "based on" the earlier work.

  A "covered work" means either the unmodified Program or a work based
on the Program.

  To "propagate" a work means to do anything with it that, without
permission, would make you directly or secondarily liable for
infringement under applicable copyright law, except executing it on a
computer or modifying a private copy.  Propagation includes copying,
distribution (with or without modification), making available to the
public, and in some countries other activities as well.

  To "convey" a work means any kind of propagation that enables other
parties to make or receive copies.  Mere interaction with a user through
a computer network, with no transfer of a copy, is not conveying.

  An interactive user interface displays "Appropriate Legal Notices"
to the extent that it includes a convenient and prominently visible
feature that (1) displays an appropriate copyright notice, and (2)
tells the user that there is no warranty for the work (except to the
extent that warranties are provided), that licensees may convey the
work under this License, and how to view a copy of this License.  If
the interface presents a list of user commands or options, such as a
menu, a prominent item in the list meets this criterion.

  1. Source Code.

  The "source code" for a work means the preferred form of the work
for making modifications to it.  "Object code" means any non-source
form of a work.

  A "Standard Interface" means an interface that either is an official
standard defined by a recognized standards body, or, in the case of
interfaces specified for a particular programming language, one that
is widely used among developers working in that language.

  The "System Libraries" of an executable work include anything, other
than the work as a whole, that (a) is included in the normal form of
packaging a Major Component, but which is not part of that Major
Component, and (b) serves only to enable use of the work with that
Major Component, or to implement a Standard Interface for which an
implementation is available to the public in source code form.  A
"Major Component", in this context, means a major essential component
(kernel, window system, and so on) of the specific operating system
(if any) on which the executable work runs, or a compiler used to
produce the work, or an object code interpreter used to run it.

  The "Corresponding Source" for a work in object code form means all
the source code needed to generate, install, and (for an executable
work) run the object code and to modify the work, including scripts to
control those activities.  However, it does not include the work's
System Libraries, or general-purpose tools or generally available free
programs which are used unmodified in performing those activities but
which are not part of the work.  For example, Corresponding Source
includes interface definition files associated with source files for
the work, and the source code for shared libraries and dynamically
linked subprograms that the work is specifically designed to require,
such as by intimate data communication or control flow between those
subprograms and other parts of the work.

  The Corresponding Source need not include anything that users
can regenerate automatically from other parts of the Corresponding
Source.

  The Corresponding Source for a work in source code form is that
same work.

  2. Basic Permissions.

  All rights granted under this License are granted for the term of
copyright on the Program, and are irrevocable provided the stated
conditions are met.  This License explicitly affirms your unlimited
permission to run the unmodified Program.  The output from running a
covered work is covered by this License only if the output, given its
content, constitutes a covered work.  This License acknowledges your
rights of fair use or other equivalent, as provided by copyright law.

  You may make, run and propagate covered works that you do not
convey, without conditions so long as your license otherwise remains
in force.  You may convey covered works to others for the sole purpose
of having them make modifications exclusively for you, or provide you
with facilities for running those works, provided that you comply with
the terms of this License in conveying all material for which you do
not control copyright.  Those thus making or running the covered works
for you must do so exclusively on your behalf, under your direction
and control, on terms that prohibit them from making any copies of
your copyrighted material outside their relationship with you.

  Conveying under any other circumstances is permitted solely under
the conditions stated below.  Sublicensing is not allowed; section 10
makes it unnecessary.

  3. Protecting Users' Legal Rights From Anti-Circumvention Law.

  No covered work shall be deemed part of an effective technological
measure under any applicable law fulfilling obligations under article
11 of the WIPO copyright treaty adopted on 20 December 1996, or
similar laws prohibiting or restricting circumvention of such
measures.

  When you convey a covered work, you waive any legal power to forbid
circumvention of technological measures to the extent such circumvention
is effected by exercising rights under this License with respect to
the covered work, and you disclaim any intention to limit operation or
modification of the work as a means of enforcing, against the work's
users, your or third parties' legal rights to forbid circumvention of
technological measures.

  4. Conveying Verbatim Copies.

  You may convey verbatim copies of the Program's source code as you
receive it, in any medium, provided that you conspicuously and
appropriately publish on each copy an appropriate copyright notice;
keep intact all notices stating that this License and any
non-permissive terms added in accord with section 7 apply to the code;
keep intact all notices of the absence of any warranty; and give all
recipients a copy of this License along with the Program.

  You may charge any price or no price for each copy that you convey,
and you may offer support or warranty protection for a fee.

  5. Conveying Modified Source Versions.

  You may convey a work based on the Program, or the modifications to
produce it from the Program, in the form of source code under the
terms of section 4, provided that you also meet all of these conditions:

    a) The work must carry prominent notices stating that you modified
    it, and giving a relevant date.

    b) The work must carry prominent notices stating that it is
    released under this License and any conditions added under section
    7.  This requirement modifies the requirement in section 4 to
    "keep intact all notices".

    c) You must license the entire work, as a whole, under this
    License to anyone who comes into possession of a copy.  This
    License will therefore apply, along with any applicable section 7
    additional terms, to the whole of the work, and all its parts,
    regardless of how they are packaged.  This License gives no
    permission to license the work in any other way, but it does not
    invalidate such permission if you have separately received it.

    d) If the work has interactive user interfaces, each must display
    Appropriate Legal Notices; however, if the Program has interactive
    interfaces that do not display Appropriate Legal Notices, your
    work need not make them do so.

  A compilation of a covered work with other separate and independent
works, which are not by their nature extensions of the covered work,
and which are not combined with it such as to form a larger program,
in or on a volume of a storage or distribution medium, is called an
"aggregate" if the compilation and its resulting copyright are not
used to limit the access or legal rights of the compilation's users
beyond what the individual works permit.  Inclusion of a covered work
in an aggregate does not cause this License to apply to the other
parts of the aggregate.

  6. Conveying Non-Source Forms.

  You may convey a covered work in object code form under the terms
of sections 4 and 5, provided that you also convey the
machine-readable Corresponding Source under the terms of this License,
in one of these ways:

    a) Convey the object code in, or embodied in, a physical product
    (including a physical distribution medium), accompanied by the
    Corresponding Source fixed on a durable physical medium
    customarily used for software interchange.

    b) Convey the object code in, or embodied in, a physical product
    (including a physical distribution medium), accompanied by a
    written offer, valid for at least three years and valid for as
    long as you offer spare parts or customer support for that product
    model, to give anyone who possesses the object code either (1) a
    copy of the Corresponding Source for all the software in the
    product that is covered by this License, on a durable physical
    medium customarily used for software interchange, for a price no
    more than your reasonable cost of physically performing this
    conveying of source, or (2) access to copy the
    Corresponding Source from a network server at no charge.

    c) Convey individual copies of the object code with a copy of the
    written offer to provide the Corresponding Source.  This
    alternative is allowed only occasionally and noncommercially, and
    only if you received the object code with such an offer, in accord
    with subsection 6b.

    d) Convey the object code by offering access from a designated
    place (gratis or for a charge), and offer equivalent access to the
    Corresponding Source in the same way through the same place at no
    further charge.  You need not require recipients to copy the
    Corresponding Source along with the object code.  If the place to
    copy the object code is a network server, the Corresponding Source
    may be on a different server (operated by you or a third party)
    that supports equivalent copying facilities, provided you maintain
    clear directions next to the object code saying where to find the
    Corresponding Source.  Regardless of what server hosts the
    Corresponding Source, you remain obligated to ensure that it is
    available for as long as needed to satisfy these requirements.

    e) Convey the object code using peer-to-peer transmission, provided
    you inform other peers where the object code and Corresponding
    Source of the work are being offered to the general public at no
    charge under subsection 6d.

  A separable portion of the object code, whose source code is excluded
from the Corresponding Source as a System Library, need not be
included in conveying the object code work.

  A "User Product" is either (1) a "consumer product", which means any
tangible personal property which is normally used for personal, family,
or household purposes, or (2) anything designed or sold for incorporation
into a dwelling.  In determining whether a product is a consumer product,
doubtful cases shall be resolved in favor of coverage.  For a particular
product received by a particular user, "normally used" refers to a
typical or common use of that class of product, regardless of the status
of the particular user or of the way in which the particular user
actually uses, or expects or is expected to use, the product.  A product
is a consumer product regardless of whether the product has substantial
commercial, industrial or non-consumer uses, unless such uses represent
the only significant mode of use of the product.

  "Installation Information" for a User Product means any methods,
procedures, authorization keys, or other information required to install
and execute modified versions of a covered work in that User Product from
a modified version of its Corresponding Source.  The information must
suffice to ensure that the continued functioning of the modified object
code is in no case prevented or interfered with solely because
modification has been made.

  If you convey an object code work under this section in, or with, or
specifically for use in, a User Product, and the conveying occurs as
part of a transaction in which the right of possession and use of the
User Product is transferred to the recipient in perpetuity or for a
fixed term (regardless of how the transaction is characterized), the
Corresponding Source conveyed under this section must be accompanied
by the Installation Information.  But this requirement does not apply
if neither you nor any third party retains the ability to install
modified object code on the User Product (for example, the work has
been installed in ROM).

  The requirement to provide Installation Information does not include a
requirement to continue to provide support service, warranty, or updates
for a work that has been modified or installed by the recipient, or for
the User Product in which it has been modified or installed.  Access to a
network may be denied when the modification itself materially and
adversely affects the operation of the network or violates the rules and
protocols for communication across the network.

  Corresponding Source conveyed, and Installation Information provided,
in accord with this section must be in a format that is publicly
documented (and with an implementation available to the public in
source code form), and must require no special password or key for
unpacking, reading or copying.

  7. Additional Terms.

  "Additional permissions" are terms that supplement the terms of this
License by making exceptions from one or more of its conditions.
Additional permissions that are applicable to the entire Program shall
be treated as though they were included in this License, to the extent
that they are valid under applicable law.  If additional permissions
apply only to part of the Program, that part may be used separately
under those permissions, but the entire Program remains governed by
this License without regard to the additional permissions.

  When you convey a copy of a covered work, you may at your option
remove any additional permissions from that copy, or from any part of
it.  (Additional permissions may be written to require their own
removal in certain cases when you modify the work.)  You may place
additional permissions on material, added by you to a covered work,
for which you have or can give appropriate copyright permission.

  Notwithstanding any other provision of this License, for material you
add to a covered work, you may (if authorized by the copyright holders of
that material) supplement the terms of this License with terms:

    a) Disclaiming warranty or limiting liability differently from the
    terms of sections 15 and 16 of this License; or

    b) Requiring preservation of specified reasonable legal notices or
    author attributions in that material or in the Appropriate Legal
    Notices displayed by works containing it; or

    c) Prohibiting misrepresentation of the origin of that material, or
    requiring that modified versions of such material be marked in
    reasonable ways as different from the original version; or

    d) Limiting the use for publicity purposes of names of licensors or
    authors of the material; or

    e) Declining to grant rights under trademark law for use of some
    trade names, trademarks, or service marks; or

    f) Requiring indemnification of licensors and authors of that
    material by anyone who conveys the material (or modified versions of
    it) with contractual assumptions of liability to the recipient, for
    any liability that these contractual assumptions directly impose on
    those licensors and authors.

  All other non-permissive additional terms are considered "further
restrictions" within the meaning of section 10.  If the Program as you
received it, or any part of it, contains a notice stating that it is
governed by this License along with a term that is a further
restriction, you may remove that term.  If a license document contains
a further restriction but permits relicensing or conveying under this
License, you may add to a covered work material governed by the terms
of that license document, provided that the further restriction does
not survive such relicensing or conveying.

  If you add terms to a covered work in accord with this section, you
must place, in the relevant source files, a statement of the
additional terms that apply to those files, or a notice indicating
where to find the applicable terms.

  Additional terms, permissive or non-permissive, may be stated in the
form of a separately written license, or stated as exceptions;
the above requirements apply either way.

  8. Termination.

  You may not propagate or modify a covered work except as expressly
provided under this License.  Any attempt otherwise to propagate or
modify it is void, and will automatically terminate your rights under
this License (including any patent licenses granted under the third
paragraph of section 11).

  However, if you cease all violation of this License, then your
license from a particular copyright holder is reinstated (a)
provisionally, unless and until the copyright holder explicitly and
finally terminates your license, and (b) permanently, if the copyright
holder fails to notify you of the violation by some reasonable means
prior to 60 days after the cessation.

  Moreover, your license from a particular copyright holder is
reinstated permanently if the copyright holder notifies you of the
violation by some reasonable means, this is the first time you have
received notice of violation of this License (for any work) from that
copyright holder, and you cure the violation prior to 30 days after
your receipt of the notice.

  Termination of your rights under this section does not terminate the
licenses of parties who have received copies or rights from you under
this License.  If your rights have been terminated and not permanently
reinstated, you do not qualify to receive new licenses for the same
material under section 10.

  9. Acceptance Not Required for Having Copies.

  You are not required to accept this License in order to receive or
run a copy of the Program.  Ancillary propagation of a covered work
occurring solely as a consequence of using peer-to-peer transmission
to receive a copy likewise does not require acceptance.  However,
nothing other than this License grants you permission to propagate or
modify any covered work.  These actions infringe copyright if you do
not accept this License.  Therefore, by modifying or propagating a
covered work, you indicate your acceptance of this License to do so.

  10. Automatic Licensing of Downstream Recipients.

  Each time you convey a covered work, the recipient automatically
receives a license from the original licensors, to run, modify and
propagate that work, subject to this License.  You are not responsible
for enforcing compliance by third parties with this License.

  An "entity transaction" is a transaction transferring control of an
organization, or substantially all assets of one, or subdividing an
organization, or merging organizations.  If propagation of a covered
work results from an entity transaction, each party to that
transaction who receives a copy of the work also receives whatever
licenses to the work the party's predecessor in interest had or could
give under the previous paragraph, plus a right to possession of the
Corresponding Source of the work from the predecessor in interest, if
the predecessor has it or can get it with reasonable efforts.

  You may not impose any further restrictions on the exercise of the
rights granted or affirmed under this License.  For example, you may
not impose a license fee, royalty, or other charge for exercise of
rights granted under this License, and you may not initiate litigation
(including a cross-claim or counterclaim in a lawsuit) alleging that
any patent claim is infringed by making, using, selling, offering for
sale, or importing the Program or any portion of it.

  11. Patents.

  A "contributor" is a copyright holder who authorizes use under this
License of the Program or a work on which the Program is based.  The
work thus licensed is called the contributor's "contributor version".

  A contributor's "essential patent claims" are all patent claims
owned or controlled by the contributor, whether already acquired or
hereafter acquired, that would be infringed by some manner, permitted
by this License, of making, using, or selling its contributor version,
but do not include claims that would be infringed only as a
consequence of further modification of the contributor version.  For
purposes of this definition, "control" includes the right to grant
patent sublicenses in a manner consistent with the requirements of
this License.

  Each contributor grants you a non-exclusive, worldwide, royalty-free
patent license under the contributor's essential patent claims, to
make, use, sell, offer for sale, import and otherwise run, modify and
propagate the contents of its contributor version.

  In the following three paragraphs, a "patent license" is any express
agreement or commitment, however denominated, not to enforce a patent
(such as an express permission to practice a patent or covenant not to
sue for patent infringement).  To "grant" such a patent license to a
party means to make such an agreement or commitment not to enforce a
patent against the party.

  If you convey a covered work, knowingly relying on a patent license,
and the Corresponding Source of the work is not available for anyone
to copy, free of charge and under the terms of this License, through a
publicly available network server or other readily accessible means,
then you must either (1) cause the Corresponding Source to be so
available, or (2) arrange to deprive yourself of the benefit of the
patent license for this particular work, or (3) arrange, in a manner
consistent with the requirements of this License, to extend the patent
license to downstream recipients.  "Knowingly relying" means you have
actual knowledge that, but for the patent license, your conveying the
covered work in a country, or your recipient's use of the covered work
in a country, would infringe one or more identifiable patents in that
country that you have reason to believe are valid.

  If, pursuant to or in connection with a single transaction or
arrangement, you convey, or propagate by procuring conveyance of, a
covered work, and grant a patent license to some of the parties
receiving the covered work authorizing them to use, propagate, modify
or convey a specific copy of the covered work, then the patent license
you grant is automatically extended to all recipients of the covered
work and works based on it.

  A patent license is "discriminatory" if it does not include within
the scope of its coverage, prohibits the exercise of, or is
conditioned on the non-exercise of one or more of the rights that are
specifically granted under this License.  You may not convey a covered
work if you are a party to an arrangement with a third party that is
in the business of distributing software, under which you make payment
to the third party based on the extent of your activity of conveying
the work, and under which the third party grants, to any of the
parties who would receive the covered work from you, a discriminatory
patent license (a) in connection with copies of the covered work
conveyed by you (or copies made from those copies), or (b) primarily
for and in connection with specific products or compilations that
contain the covered work, unless you entered into that arrangement,
or that patent license was granted, prior to 28 March 2007.

  Nothing in this License shall be construed as excluding or limiting
any implied license or other defenses to infringement that may
otherwise be available to you under applicable patent law.

  12. No Surrender of Others' Freedom.

  If conditions are imposed on you (whether by court order, agreement or
otherwise) that contradict the conditions of this License, they do not
excuse you from the conditions of this License.  If you cannot convey a
covered work so as to satisfy simultaneously your obligations under this
License and any other pertinent obligations, then as a consequence you may
not convey it at all.  For example, if you agree to terms that obligate you
to collect a royalty for further conveying from those to whom you convey
the Program, the only way you could satisfy both those terms and this
License would be to refrain entirely from conveying the Program.

  13. Remote Network Interaction; Use with the GNU General Public License.

  Notwithstanding any other provision of this License, if you modify the
Program, your modified version must prominently offer all users
interacting with it remotely through a computer network (if your version
supports such interaction) an opportunity to receive the Corresponding
Source of your version by providing access to the Corresponding Source
from a network server at no charge, through some standard or customary
means of facilitating copying of software.  This Corresponding Source
shall include the Corresponding Source for any work covered by version 3
of the GNU General Public License that is incorporated pursuant to the
following paragraph.

  Notwithstanding any other provision of this License, you have
permission to link or combine any covered work with a work licensed
under version 3 of the GNU General Public License into a single
combined work, and to convey the resulting work.  The terms of this
License will continue to apply to the part which is the covered work,
but the work with which it is combined will remain governed by version
3 of the GNU General Public License.

  14. Revised Versions of this License.

  The Free Software Foundation may publish revised and/or new versions of
the GNU Affero General Public License from time to time.  Such new versions
will be similar in spirit to the present version, but may differ in detail to
address new problems or concerns.

  Each version is given a distinguishing version number.  If the
Program specifies that a certain numbered version of the GNU Affero General
Public License "or any later version" applies to it, you have the
option of following the terms and conditions either of that numbered
version or of any later version published by the Free Software
Foundation.  If the Program does not specify a version number of the
GNU Affero General Public License, you may choose any version ever published
by the Free Software Foundation.

  If the Program specifies that a proxy can decide which future
versions of the GNU Affero General Public License can be used, that proxy's
public statement of acceptance of a version permanently authorizes you
to choose that version for the Program.

  Later license versions may give you additional or different
permissions.  However, no additional obligations are imposed on any
author or copyright holder as a result of your choosing to follow a
later version.

  15. Disclaimer of Warranty.

  THERE IS NO WARRANTY FOR THE PROGRAM, TO THE EXTENT PERMITTED BY
APPLICABLE LAW.  EXCEPT WHEN OTHERWISE STATED IN WRITING THE COPYRIGHT
HOLDERS AND/OR OTHER PARTIES PROVIDE THE PROGRAM "AS IS" WITHOUT WARRANTY
OF ANY KIND, EITHER EXPRESSED OR IMPLIED, INCLUDING, BUT NOT LIMITED TO,
THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR
PURPOSE.  THE ENTIRE RISK AS TO THE QUALITY AND PERFORMANCE OF THE PROGRAM
IS WITH YOU.  SHOULD THE PROGRAM PROVE DEFECTIVE, YOU ASSUME THE COST OF
ALL NECESSARY SERVICING, REPAIR OR CORRECTION.

  16. Limitation of Liability.

  IN NO EVENT UNLESS REQUIRED BY APPLICABLE LAW OR AGREED TO IN WRITING
WILL ANY COPYRIGHT HOLDER, OR ANY OTHER PARTY WHO MODIFIES AND/OR CONVEYS
THE PROGRAM AS PERMITTED ABOVE, BE LIABLE TO YOU FOR DAMAGES, INCLUDING ANY
GENERAL, SPECIAL, INCIDENTAL OR CONSEQUENTIAL DAMAGES ARISING OUT OF THE
USE OR INABILITY TO USE THE PROGRAM (INCLUDING BUT NOT LIMITED TO LOSS OF
DATA OR DATA BEING RENDERED INACCURATE OR LOSSES SUSTAINED BY YOU OR THIRD
PARTIES OR A FAILURE OF THE PROGRAM TO OPERATE WITH ANY OTHER PROGRAMS),
EVEN IF SUCH HOLDER OR OTHER PARTY HAS BEEN ADVISED OF THE POSSIBILITY OF
SUCH DAMAGES.

  17. Interpretation of Sections 15 and 16.

  If the disclaimer of warranty and limitation of liability provided
above cannot be given local legal effect according to their terms,
reviewing courts shall apply local law that most closely approximates
an absolute waiver of all civil liability in connection with the
Program, unless a warranty or assumption of liability accompanies a
copy of the Program in return for a fee.

                     END OF TERMS AND CONDITIONS

            How to Apply These Terms to Your New Programs

  If you develop a new program, and you want it to be of the greatest
possible use to the public, the best way to achieve this is to make it
free software which everyone can redistribute and change under these terms.

  To do so, attach the following notices to the program.  It is safest
to attach them to the start of each source file to most effectively
state the exclusion of warranty; and each file should have at least
the "copyright" line and a pointer to where the full notice is found.

    <one line to give the program's name and a brief idea of what it does.>
    Copyright (C) <year>  <name of author>

    This program is free software: you can redistribute it and/or modify
    it under the terms of the GNU Affero General Public License as published
    by the Free Software Foundation, either version 3 of the License, or
    (at your option) any later version.

    This program is distributed in the hope that it will be useful,
    but WITHOUT ANY WARRANTY; without even the implied warranty of
    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
    GNU Affero General Public License for more details.

    You should have received a copy of the GNU Affero General Public License
    along with this program.  If not, see <https://www.gnu.org/licenses/>.

Also add information on how to contact you by electronic and paper mail.

  If your software can interact with users remotely through a computer
network, you should also make sure that it provides a way for users to
get its source.  For example, if your program is a web application, its
interface could display a "Source" link that leads users to an archive
of the code.  There are many ways you could offer source, and different
solutions will be better for different programs; see section 13 for the
specific requirements.

  You should also get your employer (if you work as a programmer) or school,
if any, to sign a "copyright disclaimer" for the program, if necessary.
For more information on this, and how to apply and follow the GNU AGPL, see
<https://www.gnu.org/licenses/>."""
        
        #Delete any mention of "README_STRING" or "LICENSE_STRING"
        #and "SOURCE_CODE_STRING" from "SOURCE_CODE_STRING", as you 
        #only want the Python code in there. Also, make sure to use
        #a raw string (r''' ''') in order to avoid interpreting 
        #backslashes ("\") as escape characters. 
        SOURCE_CODE_STRING = textwrap.dedent(r'''from alive_progress import alive_bar
from copy import deepcopy
import csv
import cv2
from datetime import datetime
import glob
import json
import math
import numpy as np
import os
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageEnhance
import re
import shutil
import signal
import sys
import tempfile
import textwrap
import traceback


#The function "get_terminal_dimensions()" will return the number of columns 
#and rows in the console, to allow to properly format the text and dividers.
def get_terminal_dimensions():
    #Detect columns (width) and lines (height)
    #Returns a named tuple; default fallback is (80, 24)
    size = shutil.get_terminal_size(fallback=(80, 24))
    return int(size.columns * 0.75), int(size.lines)

#The function "hex_2_rgba_tuple()" extracts a 
#color Hex code from a string argument and returns 
#the corresponding RGBA tuple, where an A channel 
#value of 255 (fully opaque) being included if there 
#was no transparency information in the hex code string.
def hex_2_rgb_tuple(hex_input_string):
    #A search result with a pattern of three or more consecutive characters 
    #that are either a digit 0-9 or a letter among A-F (upper or lowercase) 
    #is captured in the "hex_search_result" variable. If the result wasn't 
    #"None", then the "if" statement below would run. 
    hex_search_result = re.search(r"[a-fA-F0-9]{3,}", hex_input_string)
    if hex_search_result:
        #The string from the group zero of "hex_search_result" is stored in "hex_string"
        hex_string = hex_search_result.group(0)
        #If a 3- or 4-digit shorthand hex form is used, then all of the digits will be duplicated.
        #If the 3- or 6-character hex form has been provided, then the full transparency A channel 
        #"FF" will be suffixed to the end of the hex code.
        if len(hex_string) == 3:
            hex_string = 2 * hex_string[0] + 2 * hex_string[1] + 2 * hex_string[2] + "FF"
        elif len(hex_string) == 4:
            hex_string = 2 * hex_string[0] + 2 * hex_string[1] + 2 * hex_string[2] + 2 * hex_string[3]
        elif len(hex_string) == 6:
            hex_string += "FF"
        #The "hex_string" is sliced in three sections of two characters starting
        #at the index zero and each two-character slice is casted to an integer
        #in base 16, giving the RGB values that are stored in the list "rgb_list".
        rgba_tuple = (int(hex_string[0:2], 16), int(hex_string[2:4], 16), int(hex_string[4:6], 16), int(hex_string[6:8], 16))
        return rgba_tuple

#The function "get_rgb_tuple_from_string()" will extract the R, G and B 
#channel values from a comma-separated string of digits and return the 
#tuple of RGB values if all of these values were comprised within the 
#bounds of 0-255, inclusively, or "False" otherwise. If there were 
#no regex matches for such a sequence to begin with, "None" will be returned.
def get_rgb_tuple_from_string(rgb_string):
    #In case the value of "rgb_string" was already 
    #a tuple, it will be converted to a string.
    rgb_string = str(rgb_string)
    rgb_string_candidates_hits = re.findall(r"[\d]+,[ ]*[\d]+,[ ]*[\d]+", rgb_string)
    
    if rgb_string_candidates_hits:
        rgb_tuple_candidates = [int(number_string.strip()) for number_string in rgb_string_candidates_hits[0].split(",")]
        #Making sure each RGB channel's values are within the bounds of 0 to 255, inclusively.
        filtered_out_rgb_tuple_candidates = [integer for integer in rgb_tuple_candidates if integer >= 0 and integer <= 255]
        if len(filtered_out_rgb_tuple_candidates) >= 3:
            return (filtered_out_rgb_tuple_candidates[0], filtered_out_rgb_tuple_candidates[1], filtered_out_rgb_tuple_candidates[2])
        else:
            return False        
    else:
        return None

#The function "is_valid_positive_non_zero_int_or_float" will validate the data 
#stored in the dictionary obtained from the "json_settings.json" file to make 
#sure it is not "NaN" or "Infinity" (not "math.isfinite(number)") and make sure 
#that the number either an integer or a float and also exclude negative and zero 
#numbers "number <= 0". It will return "True" if the number is a valid
#("else" statement) integer and "False" otherwise ("if" statement).
def is_valid_positive_non_zero_int_or_float(number):
    if not math.isfinite(number) or not isinstance(number, (int, float)) or number <= 0: 
        return False
    else:
        return True

#The function "is_valid_positive_int_or_float" will validate the data stored 
#in the dictionary obtained from the "json_settings.json" file to make sure 
#it is not "NaN" or "Infinity" (not "math.isfinite(number)") and make sure 
#that the number is either a positive integer or a float. It will return 
#"True" if the number is a valid ("else" statement) integer and "False" 
#otherwise ("if" statement).   
def is_valid_positive_int_or_float(number):
    if not math.isfinite(number) or not isinstance(number, (int, float)) or number < 0:
        return False
    else:
        return True

#The function "is_valid_int_or_float" will validate the data stored 
#in the dictionary obtained from the "json_settings.json" file to make sure 
#it is not "NaN" or "Infinity" (not "math.isfinite(number)") and make sure 
#that the number is either an integer or a float. It will return "True" if 
#the number is a valid ("else" statement) integer and "False" otherwise 
#("if" statement).   
def is_valid_int_or_float(number):
    if not math.isfinite(number) or not isinstance(number, (int, float)):
        return False
    else:
        return True

#The function "atomic_save()" will create a temporary JSON file with the updated changes.
#If the files is created successfully, then the files will be swapped. If a problem is 
#encountered, the temp file will be unlinked and an error log will be reported.
def atomic_save(json_settings_dictionary, json_settings_file_path_name):
    #Create a temp file in the same directory
    temp_dir = os.path.dirname(json_settings_file_path_name) or "."
    json_file_descriptor, temp_path = tempfile.mkstemp(dir=temp_dir, text=True)

    try:
        with os.fdopen(json_file_descriptor, "w", encoding="utf-8") as f:           
            #Write the default values found in "json_settings_dictionary" in the empty JSON file, 
            #with four space indentations to make it more human-readable.
            #The "ensure_ascii" argument needs to be set to "False" to 
            #avoid having the accented characters (diacritics) escaped.
            json.dump(json_settings_dictionary, f, indent=4, ensure_ascii=False)
            #Ensure the data is flushed to hardware.
            f.flush()
            #"os.fsync(f.fileno())" is required to force the OS to physically commit
            #every bit of information to the hardware storage right now, preventing 
            #a situation where an empty file might be created if the computer crashed
            #before the OS finished waiting before committing the file to memory. 
            os.fsync(f.fileno())

        #Swap the files only if the temp file was successfully generated (Atomic security)
        os.replace(temp_path, json_settings_file_path_name)
    except Exception as e:
        #Clean up temp file if something goes wrong BEFORE the swap
        if os.path.exists(temp_path):
            os.unlink(temp_path)

        #The function "write_entry_in_error_log()" will write 
        #the full technical traceback error to the error log.
        write_entry_in_error_log()

        #The function "get_terminal_dimensions()" will return the number of columns 
        #and rows in the console, to allow to properly format the text and dividers.
        columns, lines = get_terminal_dimensions()

        print("\n" + "=" * columns)
        print("CRITICAL ERRROR ENCOUNTERED")
        print("\nDetails:", e)
        print("\n" + "=" * columns)

        #Exit with error code
        sys.exit(1)

#The "clear_screen()" function will clear the CLI screen
#using the appropriate command depending on the operating system.
def clear_screen():
    #'nt' is for Windows, 'posix is for Linux/Raspberry Pi/macOS (else statement)
    os.system('cls' if os.name == 'nt' else 'clear')

#The Signal Interrupt (SIGINT) handler will
#call the "signal_interrupt_signal_handler()" function 
#when the user presses on CTRL + C to exit the app.

#The function "signal_interrupt_signal_handler()" will call
#"sys.exit(0)" to exit the program normally.
def signal_interrupt_signal_handler(sig, frame):
    sys.exit(0)

#The function "write_entry_in_error_log()" will write 
#the full technical traceback error to the error log.
def write_entry_in_error_log():
    with open("ERROR LOG.txt", "a", encoding="utf-8") as error_log:
        error_log.write(f"\n--- Error at {datetime.now()} ---\n")
        traceback.print_exc(file=error_log)

#The function "textwrap_action_strings_in_menu_action_dict()", which takes in 
#a menu action dictionary comprised of one character keys and values made up
#of a three-member tuple (action string, function, function arguments).
#The action strings ("value[0]") will be textwrapped and the modified
#dictionary will be returned.
def textwrap_action_strings_in_menu_action_dict(menu_action_dict):

    #The function "get_terminal_dimensions()" will return the number of columns 
    #and rows in the console, to allow to properly format the text and dividers.
    columns, lines = get_terminal_dimensions()

    for key, value in menu_action_dict.items():
        value[0] = textwrap.fill(value[0], columns)
    return menu_action_dict

#The function "quit_function()" will call
#"sys.exit()" with the exit code "1" meaning
#"success".
def quit_function():
    sys.exit(1)

#The function "back_to_main_menu_function()"
#will set the Boolean flags "is_in_submenu" and 
#"is_in_sub_submenu" to "False", which will break the submenu
#"while" loops and return to the main menu.
def back_to_main_menu_function(json_settings_dictionary):
    global is_in_submenu 
    global is_in_sub_submenu
    global is_in_sub_sub_submenu
    is_in_submenu = False
    is_in_sub_submenu = False
    is_in_sub_sub_submenu = False    
    return json_settings_dictionary

def back_to_submenu_function(json_settings_dictionary):
    global is_in_sub_submenu
    is_in_sub_submenu = False  
    return json_settings_dictionary

#The "invalid_menu_choice()" function will be called when the
#user enters invalid input in one of the functions called by
#the "run_menu()" function.
def invalid_menu_choice(json_settings_dictionary):
    input("\nInvalid choice, press any key to continue.")
    return json_settings_dictionary

#The function "run_menu" will retrieve and call the function
#at the appropriate choice key in the "menu_actions_dict"
def run_menu(menu_actions_dict, json_settings_dictionary):

    for key, (label, _, _) in menu_actions_dict.items():
        print(f"[{key}] {label}")

    choice = input("\nSelect an option: ").strip().lower()

    #In case the user just pressed "Enter",
    #"json_settings_dictionary" will be returned
    #(no action, this will avoid an error message).
    if choice == "":
        return json_settings_dictionary

    #If you can successfully access the "menu_actions_dict" dictionary
    #with the value of "choice", you then have access to the tuple containing
    #(function label, function, args). Indexing the tuple at the position one
    #gives the function itself, and indexing it at the position 2 gives you the
    #arguments for that function as a list, which must be unpacked with the "*" operator. 
    nested_list = menu_actions_dict.get(choice, [None, invalid_menu_choice, (json_settings_dictionary,)]) 
    return nested_list[1](*nested_list[2])

#The "reset_to_default_setting()" function will reset the setting to its default value
#found while accessing the value of the "json_default_settings_dictionary" dictionary 
#with the key "setting_label_key".
def reset_to_default_setting(setting_label_key, json_settings_dictionary, 
json_default_settings_dictionary, json_settings_file_path_name):
    json_settings_dictionary[setting_label_key] = json_default_settings_dictionary[setting_label_key]
    #The function "atomic_save()" will create a temporary JSON file with the updated changes.
    #If the files is created successfully, then the files will be swapped. If a problem is 
    #encountered, the temp file will be unlinked and an error log will be reported.
    atomic_save(json_settings_dictionary, json_settings_file_path_name)   
    return json_settings_dictionary

#The "toggle_boolean_setting()" function will set the Boolean setting found while accessing
#the "json_settings_dictionary" dictionary with the key "setting_label_key" to the opposite
#value of the current setting ("True" if the current setting is "False" and vice-versa). 
def toggle_boolean_setting(setting_label_key, json_settings_dictionary, 
json_settings_file_path_name):
    if json_settings_dictionary[setting_label_key]:
        json_settings_dictionary[setting_label_key] = False
    else:
        json_settings_dictionary[setting_label_key] = True 
    #The function "atomic_save()" will create a temporary JSON file with the updated changes.
    #If the files is created successfully, then the files will be swapped. If a problem is 
    #encountered, the temp file will be unlinked and an error log will be reported.
    atomic_save(json_settings_dictionary, json_settings_file_path_name)    
    return json_settings_dictionary

#The "set_numeric_setting()" function will set the value of the setting found while accessing
#the "json_settings_dictionary" dictionary with the key "setting_label_key" to the provided
#value ("setting_value"). 
def set_numeric_setting(setting_value, setting_label_key, json_settings_dictionary, 
json_settings_file_path_name):
    json_settings_dictionary[setting_label_key] = setting_value
    #The function "atomic_save()" will create a temporary JSON file with the updated changes.
    #If the files is created successfully, then the files will be swapped. If a problem is 
    #encountered, the temp file will be unlinked and an error log will be reported.
    atomic_save(json_settings_dictionary, json_settings_file_path_name)   
    return json_settings_dictionary

#The function "return_file_name_suffix_integer()" will extract any sequences 
#of one or more digit characters preceding the ".jpg" file extension and return 
#their integer-casted value. If there were no such digit sequences in the file name,
#then the function will return zero, as the file name must then be the first file 
#name without a numbered suffix ("my_file-.jpg" vs "my_file-0001.jpg").
#This will allow the "sorted()" method to sort padded 
#(e.g., "my_file-0001.jpg") or non-padded (e.g., "my_file-1") file names,
#provided that the numbering pattern is uniform throughout the files.
#This will prevent "my_file-10.jpg" from appearing before "my_file-2.jpg"
#in the sorted list.
def return_file_name_suffix_integer(file_name):
    digit_string_list = re.findall(r"([\d]+).jpg$", file_name)
    if digit_string_list != []:
        return int(digit_string_list[0])
    else:
        return 0
    
#If the tilt rotation angle (in degrees) isn't equal to zero, meaning that there was a tilt 
#angle, then the "x,y" coordinates of the center of the black squares will be updated using 
#the "get_new_point_coordinates_after_rotation()" function, which does the matrix multiplication 
#between the [2x3] rotation matrix around the center of the canvas, obtained by the 
#"cv2.getRotationMatrix2D" method, and the [x, y, 1]T [1x3] matrix, where T means 
#the transposed matrix ([3x1] instead of [1x3]).          
def get_point_new_coordinates_after_rotation(x, y, cols, rows, angle_degrees):
    #Rotate the image according to OpenCV's documentation,
    #where cols-1 and rows-1 are the coordinate limits (zero-indexed)

    #1. Generate the original rotation matrix around the true center, 
    #where clockwise rotations have a negative angle in mathematics
    
    M = cv2.getRotationMatrix2D(((cols-1)/2.0, (rows-1)/2.0), angle_degrees, 1.0)
    
    #The new coordinates are obtained by matrix multiplication of the 
    #rotation matrix M by [[x], [y], [1]] with a shape (3, 1), according 
    #to the following link: https://docs.opencv.org/2.4.13.7/doc/tutorials/imgproc/imgtrans/warp_affine.html.
    new_coordinates = np.matmul(M, np.array([x, y, 1]).reshape((3, 1)))

    #The "x" and "y" coordinates are obtained by accessing the indices 
    #zero and one of the [2x1] matrix "new_coordinates", respectively,
    #followed by accessing the matrix element (last "[0]").
    return round(new_coordinates[0][0]), round(new_coordinates[1][0])

#The function "rotate_image()" will rotate the "img"
#numpy array using the "getRotationMatrix2D()" and 
#"warpAffine()" OpenCV methods. 
def rotate_image(img, cols, rows, angle_degrees):
    #Rotate the image according to OpenCV's documentation,
    #where cols-1 and rows-1 are the coordinate limits (zero-indexed)

    #1. Generate the original rotation matrix around the true center, 
    #where clockwise rotations have a negative angle in mathematics
    M = cv2.getRotationMatrix2D(((cols-1)/2.0, (rows-1)/2.0), angle_degrees, 1.0)

    #3. The "warpAffine()" method will apply the rotation transformation to every pixel 
    #of the image. "BORDER_CONSTANT" will fill newly exposed background area with white (255,255,255).
    #"INTER_CUBIC" will allow better results with floating point rotation angles.
    img = cv2.warpAffine(img, M, (cols, rows),  
        borderMode=cv2.BORDER_CONSTANT, borderValue=(255,255,255),
        flags=cv2.INTER_CUBIC)

    return img

#The function "find_black_squares()" will locate the coordinates 
#of the black squares at the upper corners of the pages and calculate 
#the tilt angle and printing rescaling in order to properly segment 
#the grid cells in the "segment_scan()" function. 
def find_black_squares(
    scan_image,
    excluded_border_pixels,
    bottom_y_coordinate_for_scanning_for_black_squares,
    scan_dpi_correction_factor,
    horizontal_pixel_distance_between_center_of_the_black_squares_template):

    #The height and width of the image are stored in 
    #the "rows" and "cols" variables, respectively.
    rows=scan_image.shape[0]
    cols=scan_image.shape[1]

    #The image's numpy array is filtered using the np.where() function to convert pixels
    #lighter than 100 on the grayscale scale to 0 and darker pixels to 1. The rows are added up
    #(summation along the 1 axis) to determine how many non-white pixels there are for a given
    #y coordinate. The same is done for the columns, with a summation along the 0 axis.
    #The first 25 pixels from the edges of the image ("excluded_border_pixels") are 
    #skipped over in order to avoid shadows along these scan edges. The horizontal 
    #center of the page ("round(cols/2)") is used as a right threshold for the 
    #area where the left square is detected, as both squares are located in 
    #the upper outer edges of the page.    
    image_filtered = np.where(scan_image>100, 0, 1)

    y_pixels_left_square = np.sum(image_filtered[excluded_border_pixels:bottom_y_coordinate_for_scanning_for_black_squares,
    excluded_border_pixels:round(cols/2)], axis=1)

    x_pixels_left_square = np.sum(image_filtered[excluded_border_pixels:bottom_y_coordinate_for_scanning_for_black_squares,
    excluded_border_pixels:round(cols/2)], axis=0)

    #Only the "y" pixels where there are more than 10 "x" pixels under a grayscale value of 100
    #(which amounts to "0.2*black_square_side_dimension_in_template * scan_dpi_correction_factor"
    #when factoring in the dpi resolution correction factor) are retained in "y_pixels_left_square". 
    #The difference between the index of the first and last "y" pixels meeting these requirements 
    #will give the height of the square: (y_pixels_left_square[-1]-y_pixels_left_square[0])
    y_pixels_left_square = np.where(y_pixels_left_square > 0.2*black_square_side_dimension_in_template * scan_dpi_correction_factor)[0]

    #In order to reach the center of the square on the "y" axis, we have to add the amount of pixels needed
    #to reach the topmost coordinate of the "image_filtered" slicing used in the "np.sum()" operation
    #("excluded_border_pixels"), then add the amount of pixels within that slice to reach the topmost 
    #side of the square (y_pixels_left_square[0]), and finally add the half-height of the square
    #(y_pixels_left_square[-1]-y_pixels_left_square[0])/2).
    y_center_left_square = round(excluded_border_pixels + y_pixels_left_square[0] + (y_pixels_left_square[-1]-y_pixels_left_square[0])/2)

    x_pixels_left_square = np.where(x_pixels_left_square > 0.2*black_square_side_dimension_in_template * scan_dpi_correction_factor)[0]

    #In order to reach the center of the square on the "x" axis, we have to add the amount of pixels needed
    #to reach the leftmost coordinate of the "image_filtered" slicing used in the "np.sum()" operation
    #("excluded_border_pixels"), then add the amount of pixels within that slice to reach the leftmost 
    #vertical side of the square (x_pixels_left_square[0]), and finally add the half-width of
    #the square (x_pixels_left_square[-1]-x_pixels_left_square[0])/2).
    x_center_left_square = round(excluded_border_pixels + x_pixels_left_square[0] + (x_pixels_left_square[-1]-x_pixels_left_square[0])/2)

    #The equivalent code to the one above is used for the black square in the top right corner.  
    y_pixels_right_square = np.sum(image_filtered[excluded_border_pixels:bottom_y_coordinate_for_scanning_for_black_squares,
    round(cols/2) + 1: cols - excluded_border_pixels], axis=1)

    x_pixels_right_square =  np.sum(image_filtered[excluded_border_pixels:bottom_y_coordinate_for_scanning_for_black_squares,
    round(cols/2) + 1: cols - excluded_border_pixels], axis=0)

    y_pixels_right_square = np.where(y_pixels_right_square > 0.2*black_square_side_dimension_in_template * scan_dpi_correction_factor)[0]

    y_center_right_square = round(excluded_border_pixels + y_pixels_right_square[0] + (y_pixels_right_square[-1]-y_pixels_right_square[0])/2)

    x_pixels_right_square = np.where(x_pixels_right_square > 0.2*black_square_side_dimension_in_template * scan_dpi_correction_factor)[0]

    #In order to reach the center of the square on the "x" axis, we have to add the amount
    #of pixels needed to reach the leftmost coordinate of the "image_filtered" slicing used
    #in the "np.sum()" operation ("round(cols/2 + 1"), then add the amount of pixels
    #within that slice to reach the leftmost vertical side of the square
    #("x_pixels_right_square[0]"), and finally add the half-width of
    #the square (x_pixels_right_square[-1]-x_pixels_right_square[0])/2).
    x_center_right_square = round(cols/2 + 1 + x_pixels_right_square[0] + (x_pixels_right_square[-1]-x_pixels_right_square[0])/2)

    #The slope (delta y/ deltax) of the line connecting center of the two corner squares is 
    #calculated and will be used to determine the angle used in rotating the canvas and 
    #calculated the corrected "x, y" coordinates for the center of the black squares 
    #when accounted for the rotation around the center of the canvas.

    #If the two dots represent the center coordinate of both squares in the tilted image: 
    #       delta x
    #  .------------------  
    #                    | delta y
    #                    .  
    #Then the tangent of the tilt angle theta of the smallest 
    #angle of the right angle triangle would be equal to:
    #tan theta = delta y / delta x
    #theta = arctan(delta y / delta x)
    center_of_black_squares_delta_y = (y_center_right_square - y_center_left_square)
    center_of_black_squares_delta_x = (x_center_right_square-x_center_left_square)
    tilt_angle_radians = np.arctan2(center_of_black_squares_delta_y, center_of_black_squares_delta_x)
    tilt_angle_degrees = np.rad2deg(tilt_angle_radians)

    #If the tilt rotation angle (in degrees) isn't equal to zero, meaning that there was a tilt 
    #angle, then the "x,y" coordinates of the center of the black squares will be updated using 
    #the "get_new_point_coordinates_after_rotation()" function, which does the matrix multiplication 
    #between the [2x3] rotation matrix around the center of the canvas, obtained by the 
    #"cv2.getRotationMatrix2D" method, and the [x, y, 1]T [1x3] matrix, where T means 
    #the transposed matrix ([3x1] instead of [1x3]).  
    if tilt_angle_degrees != 0:
        x_center_left_square, y_center_left_square = get_point_new_coordinates_after_rotation(x_center_left_square, y_center_left_square, cols, rows, tilt_angle_degrees)
        x_center_right_square, y_center_right_square = get_point_new_coordinates_after_rotation(x_center_right_square, y_center_right_square, cols, rows, tilt_angle_degrees)

    #The scaling factor is calculated with the updated values of "x_center_right_square" and 
    #"x_center_left_square" (if applicable), by dividing the difference between these by the 
    #original pixel horizontal distance between these points in the original template at 300 dpi,
    #times the "scan_dpi_correction_factor" to factor in the scan resolution when calculating the 
    #scaling factor only due to rescaling when printing the page.
    print_scaling_factor = ((x_center_right_square - x_center_left_square)/  
        (horizontal_pixel_distance_between_center_of_the_black_squares_template * scan_dpi_correction_factor))

    return (print_scaling_factor, x_center_left_square, y_center_left_square, cols, rows, tilt_angle_degrees, 
        x_pixels_left_square[0], x_pixels_left_square[-1], y_pixels_left_square[0], y_pixels_left_square[-1],
        x_pixels_right_square[0], x_pixels_right_square[-1], y_pixels_right_square[0], y_pixels_right_square[-1])

#The function "segment_scan()" will use the coordinates of the black squares 
#obtained from the "find_black_squares()" function to populate the list of 
#Braille cell grid "x, y" coordinates of the slicing area at the center of each 
#grid cell "list_of_x_y_cell_segmentation_coordinates".
def segment_scan(scan_image,
    scan_dpi_correction_factor,
    print_scaling_factor, 
    x_center_left_square, 
    y_center_left_square, 
    vertical_pixel_distance_between_center_of_the_black_squares_and_top_of_grid_template,
    is_A4_format_selected,
    page_numbers_font):

    #The left "x" coordinate of the first cell of the Braille cell grid is calculated by 
    #subtracting half the black square dimension (corrected for scan dpi resolution
    #and print scaling) from the center "x" coordinate of the left black square.
    left_x_first_cell = round(x_center_left_square - 
        (black_square_side_dimension_in_template * scan_dpi_correction_factor * print_scaling_factor)/2)
    #The top "y" coordinate of the first cell of the Braille cell grid is calculated by 
    #adding the value of "vertical_pixel_distance_between_center_of_the_black_squares_and_top_of_grid_template",
    #(corrected for scan dpi resolution and print scaling) to the center "y" coordinate of the left black square.
    top_y_first_cell = round(y_center_left_square + 
        vertical_pixel_distance_between_center_of_the_black_squares_and_top_of_grid_template * 
        scan_dpi_correction_factor * print_scaling_factor)    

    #The Braille cell's corrected dimensions for the scan dpi resolution and the print scaling factor 
    #are calculated by multiplying its original dimensions in the template at 300 dpi by 
    #"scan_dpi_correction_factor" and "print_scaling_factor", respectively.
    corrected_braille_cell_width = round(braille_cell_width * scan_dpi_correction_factor * print_scaling_factor)
    corrected_braille_cell_height = round(braille_cell_height * scan_dpi_correction_factor * print_scaling_factor)
    
    #The values of "corrected_braille_cell_width_width_horizontal_spacer" and "corrected_braille_cell_height_with_vertical_spacer"
    #represent the corrected width and height of the Braille cells when including the horizontal and vertical spacers between cells,
    #respectively. These need to remain in a floating point format (not rounded), as they will be used to precisely calculate 
    #the segmentation coordinates from the top-left coordinate of the Braille cell grid.
    corrected_braille_cell_width_width_horizontal_spacer = ((braille_cell_width + horizontal_spacer_between_braille_cells) * scan_dpi_correction_factor * print_scaling_factor)
    corrected_braille_cell_height_with_vertical_spacer = ((braille_cell_height + vertical_spacer_between_braille_cells) * scan_dpi_correction_factor * print_scaling_factor)
    
    #The function "get_number_of_braille_cells_in_grid_width_and_height()" will return 
    #the number of Braille cells in each row of the grid, and the number of Braille cells 
    #in each column of the grid, which depends on whether the pages were printed in US Letter 
    #or A4 format.
    number_of_braille_cells_per_grid_row, number_of_braille_cells_per_grid_column = get_number_of_braille_cells_in_grid_width_and_height(is_A4_format_selected)
    
    #The following nested "for" loops will loop over each row of the Braille cell grid (outer "i" loop)
    #and then over each cell (columns) of each of these rows (inner "j" loop) and populate the nested 
    #list of cell segmentation coordinates "list_of_x_y_cell_segmentation_coordinates". 

    #The nested list of the cell segmentation coordinates 
    #"list_of_x_y_cell_segmentation_coordinates" has the following structure: 
    #[[[[(left_x_1, top_y_1), (right_x_1, bottom_y_1)], [(left_x_2, top_y_2), (right_x_2, bottom_y_2)], ... , [(left_x_n, top_y_n), (right_x_n, bottom_y_n)]],    #row 1, scan 1
    # [[(left_x_1, top_y_1), (right_x_1, bottom_y_1)], [(left_x_2, top_y_2), (right_x_2, bottom_y_2)], ... , [(left_x_n, top_y_n), (right_x_n, bottom_y_n)]],     #row 2, scan 1
    # [[(left_x_1, top_y_1), (right_x_1, bottom_y_1)], [(left_x_2, top_y_2), (right_x_2, bottom_y_2)], ... , [(left_x_n, top_y_n), (right_x_n, bottom_y_n)]]],    #row n, scan 1

    # [[[(left_x_1, top_y_1), (right_x_1, bottom_y_1)], [(left_x_2, top_y_2), (right_x_2, bottom_y_2)], ... , [(left_x_n, top_y_n), (right_x_n, bottom_y_n)]],    #row 1, scan 2
    # [[(left_x_1, top_y_1), (right_x_1, bottom_y_1)], [(left_x_2, top_y_2), (right_x_2, bottom_y_2)], ... , [(left_x_n, top_y_n), (right_x_n, bottom_y_n)]],     #row 2, scan 2
    # [[(left_x_1, top_y_1), (right_x_1, bottom_y_1)], [(left_x_2, top_y_2), (right_x_2, bottom_y_2)], ... , [(left_x_n, top_y_n), (right_x_n, bottom_y_n)]]]]    #row n, scan 2
    list_of_x_y_cell_segmentation_coordinates = []
    #The value of "current_y" is initialized to the top "y" coordinate 
    #of the first cell in the Braille cell grid, and will be incremented by 
    #the value of "corrected_cell_dimension" upon reaching the last 
    #pixel of every line.
    current_y = top_y_first_cell
    cumulative_height_cell_index = 0
    for i in range(number_of_braille_cells_per_grid_column):
        #The value of "current_x" is reinitialized to the left "x" coordinate 
        #of the first cell in the Braille cell grid at the start of every new line, 
        #and will be incremented by the value of "corrected_cell_dimension" 
        #at every iteration of the inner "for" loop that travels through 
        #each cell of the given row at the index "i".
        current_x = left_x_first_cell
        cumulative_width_cell_index = 0
        #At the start of every new row of cells, a new empty list is 
        #appended to the current scan at the last index of the list 
        #"list_of_x_y_cell_segmentation_coordinates" to represent 
        #the start of the new row being iterated over in the 
        #inner "for" loop.
        list_of_x_y_cell_segmentation_coordinates.append([])
        for j in range(number_of_braille_cells_per_grid_row):
                       
            #The left "x" coordinate of the current braille cell is calculated by 
            #adding the product of the cell index "j" in the current row by the 
            #floating point (not rounded) value of the width of the Braille
            #cell, including the horizontal spacer between cells, which has 
            #been corrected for the printing scaling factor ("print_scaling_factor")
            #and the scan resolution correction factor ("scan_dpi_correction_factor").
            left_x = round(left_x_first_cell + j*corrected_braille_cell_width_width_horizontal_spacer)
            #The right "x" coordinate of the slice area is calculated by 
            #adding the corrected width of the Braille cell to its left 
            #"x" coordinate.
            right_x = left_x + corrected_braille_cell_width
            
            #The top "y" coordinate of the current braille cell is calculated by 
            #adding the product of the cell index "i" in the current column by the 
            #floating point (not rounded) value of the height of the Braille
            #cell, including the vertical spacer between cells, which has 
            #been corrected for the printing scaling factor ("print_scaling_factor")
            #and the scan resolution correction factor ("scan_dpi_correction_factor").
            top_y = round(top_y_first_cell + i*corrected_braille_cell_height_with_vertical_spacer)
            #The bottom "y" coordinate of the slice area is calculated by 
            #adding the corrected height of the Braille cell to its top 
            #"y" coordinate.
            bottom_y = top_y + corrected_braille_cell_height
            
            #The current top-left and bottom-right corners of the 
            #current Braille cell are appended at the end of the 
            #sublist corresponding to the current row of Braille cells.
            list_of_x_y_cell_segmentation_coordinates[-1].append(
            [(left_x, top_y), (right_x, bottom_y)])

            #If the current cell isn't the last one in the current row of the Braille cell grid and it also 
            #isn't the last column in the grid, meaning that there are remaining Braille cells
            #to be processed on the current row, then the "current_x" value will be incremented by 
            #the value of "corrected_cell_dimension" and the cumulative with cell index will be 
            #incremented by one to move on to the next cell to the right.
            if (cumulative_width_cell_index < number_of_braille_cells_per_grid_row - 1):
               cumulative_width_cell_index += 1
            #Otherwise, the code will increment the value of "current_y" by the value of 
            #"corrected_cell_dimension" and the cumulative height cell index will be 
            #incremented by one, provided that the current row isn't the last one in 
            #the Braille cell grid nor the pixel art canvas, in which case the value of 
            #"list_of_x_y_cell_segmentation_coordinates" will be returned instead,
            #as there are no more rows to be processed on this scan.
            else:
                if (cumulative_height_cell_index == number_of_braille_cells_per_grid_column - 1):
                    return list_of_x_y_cell_segmentation_coordinates 
                cumulative_height_cell_index += 1
                break

#The function "find_squares_and_segment_scan()" will first find the
#coordinates of the black squares by calling the "find_black_squares()"
#function. The canvas will be rotated if a tilt was detected, and then 
#the slicing area in each square cell of the Braille cell grid will be appended 
#to the "list_of_x_y_cell_segmentation_coordinates" list in the "segment_scan()"
#function. Finally, the segmentation results will be drawn onto a copy of the scans 
#to convey the results to the user.
def find_squares_and_segment_scan(
    scan_image,
    JPEG_file_name,
    scans_folder_path,
    excluded_border_pixels, 
    bottom_y_coordinate_for_scanning_for_black_squares,
    template_pixel_width_at_300_dpi,
    scan_dpi_correction_factor,
    horizontal_pixel_distance_between_center_of_the_black_squares_template,
    vertical_pixel_distance_between_center_of_the_black_squares_and_top_of_grid_template,
    brightness_level,
    contrast_level,
    paper_color_filter_threshold,
    is_A4_format_selected,
    page_numbers_font):       

    #The function "find_black_squares()" will locate the coordinates 
    #of the black squares at the upper corners of the pages and calculate 
    #the tilt angle and printing rescaling in order to properly segment 
    #the grid cells in the "segment_scan()" function. 
    (print_scaling_factor, x_center_left_square, y_center_left_square, cols, rows, 
    tilt_angle_degrees, left_x_left_square, right_x_left_square, top_y_left_square, bottom_y_left_square,
    left_x_right_square, right_x_right_square, top_y_right_square, bottom_y_right_square) = find_black_squares(
            scan_image,
            excluded_border_pixels,
            bottom_y_coordinate_for_scanning_for_black_squares,
            scan_dpi_correction_factor,
            horizontal_pixel_distance_between_center_of_the_black_squares_template      
            )

    #If the value of "tilt_angle_degrees" isn't zero, meaning that the 
    #canvas needs to be rotated to correct the tilt, then the "if" 
    #statement below will run.
    if tilt_angle_degrees != 0:

        #The slice coordinates for the pixels at the center of the page 
        #(excluding those from the left, right, top and bottom margins)
        #are stored in the variable "slice_center_of_page" through the
        #use of the NumPy "np.s_" indexing routine.
        slice_center_of_page = np.s_[
            excluded_border_pixels : rows - excluded_border_pixels,
            excluded_border_pixels : cols - excluded_border_pixels]

        #Select everything except the center of the page by
        #creating a Boolean mask initialized to "True" (1) in 
        #every position.
        spatial_mask_margins_of_page = np.ones(scan_image.shape, dtype = bool)
        #Set the values of the indices in the center of the page
        #to "False".
        spatial_mask_margins_of_page[slice_center_of_page] = False

        #A new array filled with light gray pixels ("rgb(200, 200, 200)")
        #will be used to replace all pixels found in the excluded margin 
        #of the unrotated image with light gray pixels that will not interfere 
        #with the detection of the black squares, as the grayscale threshold 
        #for the detection of the black squares is 100 (vs 200). This way,
        #the user will know whether the image was rotated, and which pixels 
        #in the excluded border were lost.
        light_gray_array = np.full_like(scan_image, [200])
        #The "scan_image" is sliced to replace the margins by 
        #the corresponding pixels in the light gray array.
        scan_image[spatial_mask_margins_of_page] = light_gray_array[spatial_mask_margins_of_page]

        #The function "rotate_image()" will rotate the "img"
        #numpy array using the "getRotationMatrix2D()" and 
        #"warpAffine()" OpenCV methods. 
        scan_image = rotate_image(scan_image, cols, rows, tilt_angle_degrees)
        
        #The function "find_black_squares()" will locate the coordinates 
        #of the black squares at the upper corners of the pages and calculate 
        #the tilt angle and printing rescaling in order to properly segment 
        #the grid cells in the "segment_scan()" function. 

        #The function is called once again to locate the 
        #black squares in the rotated canvas.
        (print_scaling_factor, x_center_left_square, y_center_left_square, cols, rows, 
        tilt_angle_degrees, left_x_left_square, right_x_left_square, top_y_left_square, bottom_y_left_square,
        left_x_right_square, right_x_right_square, top_y_right_square, bottom_y_right_square) = find_black_squares(
            scan_image,
            excluded_border_pixels,
            bottom_y_coordinate_for_scanning_for_black_squares,
            scan_dpi_correction_factor,
            horizontal_pixel_distance_between_center_of_the_black_squares_template      
            )

    #In order to give as much headspace above the darkest hue to separate 
    #the darkest gray, lighter gray and paper color during the contrast step,
    #it is recommended to bring the brightness level down such that the darkest 
    #hue has a RGB value slightly above true black "rgb(0, 0, 0)" (to avoid 
    #overly darkening the image and reducing the spread between the dark and 
    #light gray colors). When scanning the images drawn with HB lead at the 
    #normal (+0) lightness setting, a brightness level setting of -50 seemed 
    #optimal.
    if brightness_level != 0:
        scan_image = np.clip(scan_image.astype(np.float32) + brightness_level, 0, 255).astype(np.uint8)

    #Possible values to increase contrast: >1 to about 3
    #A contrast level of 1.1-1.2 seemed optimal in increasing 
    #the gap between the darkest gray, the lighter gray and 
    #the page color, after bringing the brightness down by 
    #about 50 to bring the darkest gray close to zero (thus 
    #creating more headspace to spread out the colors).
    if contrast_level != 1 and contrast_level >= 0:
        #In order to change the contrast without affecting the overall brightness, 
        #we need to scale the pixel values around a midpoint (128 for 8-bit images 
        #with values comprised between 0-255). This pushes light pixels closer to 
        #white (255) and dark pixels closer to black (0).
        midpoint = 128.0
        scan_image = np.clip(midpoint + (scan_image.astype(np.float32) - midpoint) * contrast_level, 0, 255).astype(np.uint8)

    #Apply a cutoff value that is equal to or slightly lower than the 
    #average RGB value for the page color, after the brightness and contrast 
    #adjustments have been made. This way, the white page color will be set 
    #to 255 and will be much lighter than the darkened light HB lead strokes. 
    #In my case, a cutoff value of 210 worked well.
    if paper_color_filter_threshold != 255:
        scan_image = np.where(scan_image > paper_color_filter_threshold, 245, scan_image)

    #The nested list of the cell segmentation coordinates 
    #"list_of_x_y_cell_segmentation_coordinates" has the following structure: 
    #[[[[(left_x_1, top_y_1), (right_x_1, bottom_y_1)], [(left_x_2, top_y_2), (right_x_2, bottom_y_2)], ... , [(left_x_n, top_y_n), (right_x_n, bottom_y_n)]],    #row 1, scan 1
    # [[(left_x_1, top_y_1), (right_x_1, bottom_y_1)], [(left_x_2, top_y_2), (right_x_2, bottom_y_2)], ... , [(left_x_n, top_y_n), (right_x_n, bottom_y_n)]],     #row 2, scan 1
    # [[(left_x_1, top_y_1), (right_x_1, bottom_y_1)], [(left_x_2, top_y_2), (right_x_2, bottom_y_2)], ... , [(left_x_n, top_y_n), (right_x_n, bottom_y_n)]]],    #row n, scan 1

    # [[[(left_x_1, top_y_1), (right_x_1, bottom_y_1)], [(left_x_2, top_y_2), (right_x_2, bottom_y_2)], ... , [(left_x_n, top_y_n), (right_x_n, bottom_y_n)]],    #row 1, scan 2
    # [[(left_x_1, top_y_1), (right_x_1, bottom_y_1)], [(left_x_2, top_y_2), (right_x_2, bottom_y_2)], ... , [(left_x_n, top_y_n), (right_x_n, bottom_y_n)]],     #row 2, scan 2
    # [[(left_x_1, top_y_1), (right_x_1, bottom_y_1)], [(left_x_2, top_y_2), (right_x_2, bottom_y_2)], ... , [(left_x_n, top_y_n), (right_x_n, bottom_y_n)]]]]    #row n, scan 2

    #The function "segment_scan()" will use the coordinates of the black squares 
    #obtained from the "find_black_squares()" function to populate the list of 
    #Braille cell grid "x, y" coordinates of the slicing area at the center of each 
    #grid cell "list_of_x_y_cell_segmentation_coordinates".
    list_of_x_y_cell_segmentation_coordinates = segment_scan(
        scan_image,
        scan_dpi_correction_factor,
        print_scaling_factor, 
        x_center_left_square, 
        y_center_left_square,         
        vertical_pixel_distance_between_center_of_the_black_squares_and_top_of_grid_template,
        is_A4_format_selected,
        page_numbers_font)
   
    #A RGB NumPy array is generated through a depth wise stack operation,
    #thus allowing the colored rectangles to be visible.
    scan_image_copy = np.dstack((scan_image, scan_image, scan_image))
    
    #Left black square: A red rectangle is 
    #drawn so as to outline the black square
    cv2.rectangle(scan_image_copy, 
    (left_x_left_square + excluded_border_pixels, top_y_left_square + excluded_border_pixels), 
    (right_x_left_square + excluded_border_pixels, bottom_y_left_square + excluded_border_pixels), 
    (0,0,255),
    3)

    #Left black square: A blue rectangle is drawn so as to outline the
    #slicing region of the original "image_filtered" for the "np.sum" operation
    cv2.rectangle(scan_image_copy, 
    (excluded_border_pixels, excluded_border_pixels), 
    (round(cols/2), bottom_y_coordinate_for_scanning_for_black_squares), 
    (255,0,0),
    3)

    #Right black square: A red rectangle is 
    #drawn so as to outline the black square
    cv2.rectangle(scan_image_copy, 
    (left_x_right_square + round(cols/2) + 1, top_y_right_square + excluded_border_pixels), 
    (right_x_right_square + round(cols/2) + 1, bottom_y_right_square + excluded_border_pixels), 
    (0,0,255),
    3)

    #Right black square: A blue rectangle is drawn so as to outline the
    #slicing region of the original "image_filtered" for the "np.sum" operation
    cv2.rectangle(scan_image_copy, 
    (round(cols/2) + 1, excluded_border_pixels), 
    (cols-excluded_border_pixels, bottom_y_coordinate_for_scanning_for_black_squares), 
    (255,0,0),
    3)
    
    #A green square is drawn in the middle of every cell of 
    #the current scan being processed at the last index of 
    #the list "list_of_x_y_cell_segmentation_coordinates" to 
    #indicate the area where the colored pixel information 
    #will be extracted.
    for line in list_of_x_y_cell_segmentation_coordinates:
        for cell in line:
            cv2.rectangle(scan_image_copy, 
            cell[0], 
            cell[1], 
            (0,255,0),
            2)

    JPEG_images_with_rectangles_folder_name = "JPEG images with rectangles"    
    if not os.path.exists(os.path.join(scans_folder_path, JPEG_images_with_rectangles_folder_name)):
        os.makedirs(os.path.join(scans_folder_path, JPEG_images_with_rectangles_folder_name))

    (cv2.imwrite(os.path.join(scans_folder_path, JPEG_images_with_rectangles_folder_name, JPEG_file_name.removesuffix(".jpg") +
    ' (segmentation results).jpg'), scan_image_copy))

    return list_of_x_y_cell_segmentation_coordinates, scan_image


#The function "get_braille_subcell_average_grayscale_values()" will cycle through every
#Braille cell of every nested list in "list_of_x_y_cell_segmentation_coordinates" representing 
#the different rows on the notebook page scan and split it further into six square subcells 
#where the dots may be present. It will then calculate the average grayscale value for each 
#subcell within a Braille cell and return a nested list of the results in the following 
#format: [[[row_1_braille_cell_1_subcell_1, row_1_braille_cell_1_subcell_2, row_1_braille_cell_1_subcell_3, 
#       row_1_braille_cell_1_subcell_4, row_1_braille_cell_1_subcell_5, row_1_braille_cell_1_subcell_6], 
#
#       [row_1_braille_cell_2_subcell_1, row_1_braille_cell_2_subcell_2, row_1_braille_cell_2_subcell_3, 
#       row_1_braille_cell_2_subcell_4, row_1_braille_cell_2_subcell_5, row_1_braille_cell_2_subcell_6],

#       etc.. ]]
def get_braille_subcell_average_grayscale_values(scan_image, list_of_x_y_cell_segmentation_coordinates):
    
    list_of_braille_subcell_average_grayscale_values = []
    #Cycle through all of the rows of Braille cells in outer loop.
    for row in list_of_x_y_cell_segmentation_coordinates:
        list_of_braille_subcell_average_grayscale_values.append([])
        #Cycle through all of the Brille cells on any given row in the inner loop.
        for braille_cell in row:
            #The central "x" coordinate of the Braille cell is calculated by adding 
            #half the cell width ("(braille_cell[1][0] - braille_cell[0][0])/2") to the 
            #left "x" coordinate of the Braille cell.
            
            #The "[1]" in "braille_cell[1][0]" means the bottom-right "x,y" coordinates
            #of the Braille cell, whille the "[0]" designates the right "x" coordinate.
            middle_x = round(braille_cell[0][0] + (braille_cell[1][0] - braille_cell[0][0])/2)
        
            #The Braille cell needs to be divided into thirds on the vertical axis,
            #as there are three rows of two subcells (14, 25, and 36).
            third_of_cell_height = (braille_cell[1][1] - braille_cell[0][1])/3
            #The "y" coordinate of the first horizontal Braille cell divider 
            #is calculated by adding a third of the cell's height to the top 
            #"y" coordinate of the Braille cell.            
            first_horizontal_divider_y = round(braille_cell[0][1] + third_of_cell_height)
            #The "y" coordinate of the first horizontal Braille cell divider 
            #is calculated by adding two thirds of the cell's height to the top 
            #"y" coordinate of the Braille cell.
            second_horizontal_divider_y = round(braille_cell[0][1] + 2 * third_of_cell_height)
        
            #The slice coordinates for the pixels for each 
            #subcell corresponding to a dot's position in 
            #the Braille cell are obtained through
            #use of the NumPy "np.s_" indexing routine.
            
            #dot 1  dot 4
            #dot 2  dot 5
            #dot 3  dot 6
            slice_dot_1 = np.s_[
                braille_cell[0][1] : first_horizontal_divider_y,
                braille_cell[0][0] : middle_x]
                
            slice_dot_2 = np.s_[
                first_horizontal_divider_y : second_horizontal_divider_y,
                braille_cell[0][0] : middle_x]
                
            slice_dot_3 = np.s_[
                second_horizontal_divider_y : braille_cell[1][1],
                braille_cell[0][0] : middle_x]
                
            slice_dot_4 = np.s_[
                braille_cell[0][1] : first_horizontal_divider_y,
                middle_x : braille_cell[1][0]]
                
            slice_dot_5 = np.s_[
                first_horizontal_divider_y : second_horizontal_divider_y,
                middle_x : braille_cell[1][0]]
                
            slice_dot_6 = np.s_[
                second_horizontal_divider_y : braille_cell[1][1],
                middle_x : braille_cell[1][0]]
        
            
            list_of_slices = [slice_dot_1, slice_dot_2, slice_dot_3, slice_dot_4, slice_dot_5, slice_dot_6]
            
            #A new sublist is appended to the current row at index "-1" of 
            #"list_of_braille_subcell_average_grayscale_values" for the 
            #current Braille cell's six subcell average grayscale values.
            list_of_braille_subcell_average_grayscale_values[-1].append([])
            
            #Each subcell of the Braille cell (corresponding to the location 
            #of the dots 1, 2, 3, 4, 5, and 6 in that sequence) will be sliced 
            #using the corresponding "np.s_" object and the average grayscale
            #value for all pixels within that slice will be appended to the 
            #current Braille cell at the index "[-1][-1]" of 
            #"list_of_braille_subcell_average_grayscale_values", with 
            #the first "[-1]" designating the current row of Braille cells 
            #and the second "[-1]" indicating the current Braille cell on that row.
            for slice in list_of_slices:
                subcell_average_grayscale_value = np.average(scan_image[slice])
                list_of_braille_subcell_average_grayscale_values[-1][-1].append(subcell_average_grayscale_value)
    
    return list_of_braille_subcell_average_grayscale_values
 

#When the capitalization symbol indicator "⠠" is encountered, capitalization is
#applied only to the following letter. In this case, as capitalized letters begin
#every sentence and are thus so common, the ".upper()" method is applied to the letter
#instead of framing it with the RTF commands 'r"\caps"' and 'r"\caps0⠀"'. This
#step is done once all of the indicators for capitalization passages ("⠠⠠⠠") and
#words ("⠠⠠") have been dealt with.
def handle_braille_capitalization_symbols(ocr_string, uppercase_prefix_braille_character):
     
    capitalization_symbol_matches = re.finditer(uppercase_prefix_braille_character, ocr_string)
    capitalization_symbol_match_indices = [match.start() for match in capitalization_symbol_matches]

    for i in range(len(capitalization_symbol_match_indices)-1, -1, -1):
        letter_after_capitalization_symbol = ocr_string[capitalization_symbol_match_indices[i]+1].upper()
        if capitalization_symbol_match_indices[i] == 0:
            ocr_string = (letter_after_capitalization_symbol +
            ocr_string[capitalization_symbol_match_indices[i]+2:])
        elif capitalization_symbol_match_indices[i] == len(ocr_string)-2:
            ocr_string = (ocr_string[:capitalization_symbol_match_indices[i]]
             + letter_after_capitalization_symbol)
        elif capitalization_symbol_match_indices[i] < len(ocr_string)-2:
            ocr_string = (ocr_string[:capitalization_symbol_match_indices[i]]
            + letter_after_capitalization_symbol + ocr_string[capitalization_symbol_match_indices[i] + 2:])
    return ocr_string


#The function "get_opening_formatting_rtf_command_from_prolog()" will extract 
#the character style formatting information from the RTF prolog text file
#for the character style at the index "character_style_index" (e.g., "\cs4")
#and return them as a string.

#When modifying the character styles ("\csN", where N is the index of the character style) 
#of the RTF prolog text file "rtf_prolog.txt", it is important to keep them numbered as such:
#\cs4: Italics Character Style
#\cs5: Caps Character Style
#\cs6: Bold Character Style
#\cs7: Underline Character Style
#\cs8: Script Braille Formatting Indicator Character Style
#\cs9: Smallcaps Character Style

#Also, you must avoid including spaces between any formating commands and include a space after your 
#last formatting command, as in the following example:
#{\*\cs4\additive\f0\fs{default_body_font_size_half_points}\i \sbasedon3 Italics Character Style;}

#The reason for this is that the code procedurally extracts all of the formatting information 
#from these styles when applying character style information to the RTF file when processing 
#English language Braille.
def get_opening_formatting_rtf_command_from_prolog(character_style_index, rtf_prolog_text):     

    #Find any instances of "cs" plus the string form of the value of "character_style_index",
    #followed by a sequence of one or more characters differing from a closing curly bracket 
    #(which must be included twice to escape it in an f-string) and a closing curly bracket.
    character_style_regex_pattern = f"\\\\cs{character_style_index}[^}}]+}}"
    
    opening_italics_rtf_command_hits = re.findall(character_style_regex_pattern, rtf_prolog_text)
    #If there were no hits for the pattern in the string extracted from 
    #the "rtf_prolog.txt" file, then a similar search will be made in 
    #the "default_rtf_prolog_text" string instead.
    if not opening_italics_rtf_command_hits:
        opening_italics_rtf_command_hits = re.findall(character_style_regex_pattern, default_rtf_prolog_text) 
    #Any instances of "\additive" are removed, as they are only used in the stylesheet in the prolog.
    opening_formatting_rtf_command = re.sub(r"[ ]*\\additive[ ]*", "", opening_italics_rtf_command_hits[0])
    #The users were instructed to only include a space after the last character formatting RTF command
    #(e.g., "\i"), so selecting the first element of the split string at index zero will select 
    #all of the RTF formatting commands that apply to that character style, as they need to 
    #be used in the text as well. An opening curly bracket is added at the start of the 
    #resulting string and a space is added after the last formatting command. 
    #The resulting string should look something like this:
    #"{cs4\f0\fs24\i "
    opening_formatting_rtf_command = "{" + opening_formatting_rtf_command.split(" ")[0] + " "
    
    return opening_formatting_rtf_command
      
      
#The typeform RTF commands (e.g., r"⠸⠡⠊['⠀']?") will be located using the "re.finditer()" 
#method and will be sliced out to replace them with the character style RTF commands. 
#When assembling the "ocr_string", the text up to the typeform RTF command 
#will be added. The character style RTF command is then inserted, followed 
#by the final portion of the "ocr_string", starting at a number of characters
#corresponding to the length of the typeform RTF command that was sliced out 
#passed its index in the string before modifications. The changes are made 
#in reverse order to prevent indexing issues.
def apply_character_styles_to_i_caps_b_ul_scaps(
    ocr_string, 
    opening_rtf_command,
    closing_rtf_command,
    character_style_index,
    rtf_prolog_text):
    
    opening_rtf_command_matches = re.finditer(opening_rtf_command, ocr_string)
    closing_rtf_command_matches = re.finditer(closing_rtf_command, ocr_string)
    if opening_rtf_command_matches and closing_rtf_command_matches: 

        opening_rtf_command_matches = [match for match in opening_rtf_command_matches]
        closing_rtf_command_matches = [match for match in closing_rtf_command_matches]
    
        opening_rtf_command_match_indices = [match.start() for match in opening_rtf_command_matches]
        closing_rtf_command_match_indices = [match.start() for match in closing_rtf_command_matches]
        
        #We need to remove duplicates (e.g., the opening RTF command would also be found 
        #in the closing RTF command, which contains the numeral zero suffixed to the starting 
        #RTF command. This way, we will be able to make sure that there are as many opening 
        #RTF commands (e.g., r"⠸⠡⠊['⠀']?") as there are closing RTF commands (e.g., r"⠸⠡⠊['⠀']?⠼⠚")
        #so as to avoid introducing mismatched curly braces while substituting the RTF commands for the 
        #curly bracketed character style RTF command.
        opening_rtf_command_match_indices = [index for index in opening_rtf_command_match_indices if index not in closing_rtf_command_match_indices]
        #The closing match lengths will allow the code to skip over the Braille RTF command 
        #when it is slicing it out and replacing it with the character style RTF command.
        closing_match_lengths = [len(match[0]) for match in closing_rtf_command_matches]
        #Only substitute the character style RTF commands for the normal typeform RTF commands 
        #if the number of matches is equal, thus avoiding having mismatched curly braces.
        if (opening_rtf_command_match_indices and closing_rtf_command_match_indices and 
        len(opening_rtf_command_match_indices) == len(closing_rtf_command_match_indices)):
            for i in range(len(closing_rtf_command_match_indices)-1, -1, -1):
                #The closing RTF command is substituted for a closing curly bracket.
                ocr_string = ocr_string[:closing_rtf_command_match_indices[i]] + "}" + ocr_string[closing_rtf_command_match_indices[i]+closing_match_lengths[i]:]
                
            #As changes were made to the "ocr_string", the values of "opening_rtf_command_matches"
            #and "opening_rtf_command_match_indices" both need to be reinitialized.
            opening_rtf_command_matches = re.finditer(opening_rtf_command, ocr_string)
            opening_rtf_command_matches = [match for match in opening_rtf_command_matches]
            #This time there won't be duplicates, as the closing RTF tags (the same as the 
            #opening tags with a zero suffix) have been substituted.
            opening_rtf_command_match_indices = [match.start() for match in opening_rtf_command_matches]
            opening_match_lengths = [len(match[0]) for match in opening_rtf_command_matches]
            #The character style RTF command is extracted from the RTF prolog text string 
            #in the "get_opening_formatting_rtf_command_from_prolog()" function.
            character_style_rtf_command = get_opening_formatting_rtf_command_from_prolog(character_style_index, rtf_prolog_text)
            for i in range(len(opening_rtf_command_match_indices)-1, -1, -1):
                ocr_string = ocr_string[:opening_rtf_command_match_indices[i]] + character_style_rtf_command + ocr_string[opening_rtf_command_match_indices[i]+opening_match_lengths[i]:]

    return ocr_string


#The function "process_braille_typeform_indicators()" will turn the English Braille 
#italics, bold, underline indicators into their respective RTF commands. 
#It will also deal with the capitalization passage and word indicators.
#the capitalization symbol indicators will be dealt with in the  
#"handle_braille_capitalization_symbols()" function.
def process_braille_typeform_indicators(
    ocr_string, 
    ocr_output_file_format, 
    rtf_prolog_text):

    if ocr_output_file_format == "TXT":
        opening_caps_rtf_command = r"\caps "
        closing_caps_rtf_command = r"\caps0 "
        
        opening_italics_rtf_command = r"\i "
        closing_italics_rtf_command = r"\i0 "
        
        opening_bold_rtf_command = r"\b "
        closing_bold_rtf_command = r"\b0 "
        
        opening_underline_rtf_command = r"\ul "
        closing_underline_rtf_command = r"\ul0 "
        
        opening_script_rtf_command = get_opening_formatting_rtf_command_from_prolog(8, rtf_prolog_text)
    
    #Every RTF opening command except the script one 
    #(which always an opening "{" even for TXT files) 
    #will have any "{" characters replaced by an empty 
    #string when dealing with symbol indicators.
    elif ocr_output_file_format == "RTF":
        
        #The function "get_opening_formatting_rtf_command_from_prolog()" will extract 
        #the character style formatting information from the RTF prolog text file
        #for the character style at the index "character_style_index" (e.g., "\cs4")
        #and return them as a string.
        
        #When modifying the character styles ("\csN", where N is the index of the character style) 
        #of the RTF prolog text file "rtf_prolog.txt", it is important to keep them numbered as such:
        #\cs4: Italics Character Style
        #\cs5: Caps Character Style
        #\cs6: Bold Character Style
        #\cs7: Underline Character Style
        #\cs8: Script Braille Formatting Indicator Character Style
        #\cs9: Smallcaps Character Style
        
        #Also, you must avoid including spaces between any formating commands and include a space after your 
        #last formatting command, as in the following example:
        #{\*\cs4\additive\f0\fs{default_body_font_size_half_points}\i \sbasedon3 Italics Character Style;}
        
        #The reason for this is that the code procedurally extracts all of the formatting information 
        #from these styles when applying character style information to the RTF file when processing 
        #English language Braille.
        opening_italics_rtf_command = get_opening_formatting_rtf_command_from_prolog(4, rtf_prolog_text)
        opening_caps_rtf_command = get_opening_formatting_rtf_command_from_prolog(5, rtf_prolog_text)
        opening_bold_rtf_command = get_opening_formatting_rtf_command_from_prolog(6, rtf_prolog_text)
        opening_underline_rtf_command = get_opening_formatting_rtf_command_from_prolog(7, rtf_prolog_text)
        opening_script_rtf_command = get_opening_formatting_rtf_command_from_prolog(8, rtf_prolog_text)
        
        closing_italics_rtf_command = r"}"
        closing_caps_rtf_command = r"}"
        closing_bold_rtf_command = r"}"
        closing_underline_rtf_command = r"}"

    #The following sections deal with text formatting such as capitalization, italics,
    #bold, underline, script, superscript and subscript. These modifications need to be
    #performed after dealing with the contractions and ambiguities, since the code often checks
    #for the presence of letters before a given match, and the formatting inserts closing
    #Rich Text Formatting (RTF) commands that end with zero (such as "\b0"). If a contraction were to
    #be located right after a bold letter, for instance, the previous character
    #would no longer be a letter, but a digit or a space(ex: "⠠ ⠁⠒⠨⠞" or "account", would be converted
    #to "\b ⠁\b0 ⠒⠨⠞" or  \b⠁\b0⠒⠨⠞, depending on whether or not the optional space
    #is inserted after the RTF commands. In any case, the "⠒" character wouldn't have letters on
    #either side and would then be converted to ":".

    #The following section deals with capitalization/uppercase.
    #When the capitalization passage indicator "⠠⠠⠠" is encountered, capitalization
    #continues until the capitalization terminator symbol ("⠠⠄") is met.
    capitalization_passage_matches = re.finditer("⠠⠠⠠", ocr_string)
    capitalization_passage_match_indices = [match.start() for match in capitalization_passage_matches]
    for i in range(len(capitalization_passage_match_indices)-1, -1, -1):
        try:
            index_capitalization_terminator = (ocr_string
            .index("⠠⠄", capitalization_passage_match_indices[i]+3))
            passage_string = (opening_caps_rtf_command +
            ocr_string[capitalization_passage_match_indices[i]+3:index_capitalization_terminator] +
            closing_caps_rtf_command)
            ocr_string = (ocr_string[:capitalization_passage_match_indices[i]] +
            passage_string + ocr_string[index_capitalization_terminator+2:])
        #If the user forgot to put the termination symbols "⠠⠄" to close an capitalization passage
        #or if the OCR misassigned the Braille characters within the termination symbols, these opening
        #capitalization symbols ("⠠⠠⠠") will be changed to an error message to guide the user in
        #proofreading their text.
        except:
            ocr_string = (ocr_string[:capitalization_passage_match_indices[i]] +
            "[Transcription note: a capitalization passage indicator was located here, but no capitalization terminators were found after it.] " +
            ocr_string[capitalization_passage_match_indices[i]+3:])

    #When the capitalization word indicator "⠠⠠" is encountered, capitalization continues
    #until one of the following are met: an empty Braille cell (u"\u2800") or the capitalization
    #termination symbol ("⠠⠄"). As the different formatting terminators (u"\u2800", "⠠⠄") have
    #different lengths, it is important to register the length of the terminator, to skip over
    #the correct amount of characters ("terminator_length") when adding to the updated
    #"ocr_string" what comes after the terminator:
    #("ocr_string[index_capitalization_terminator+terminator_length:]").
    capitalization_word_matches = re.finditer("⠠⠠", ocr_string)
    capitalization_word_match_indices = [match.start() for match in capitalization_word_matches]
    for i in range(len(capitalization_word_match_indices)-1, -1, -1):
        word_starting_index = capitalization_word_match_indices[i]+2
        #The "terminator_found" variable is set to its default value of "False" and will
        #be changed to "True" when a character does not match one found in the
        #"braille_alphabet" list or if the character is either an empty Braille cell (u"\u2800")
        #or the capitalization termination symbol ("⠠⠄"). The index of this character will
        #be stored in the "index_capitalization_terminator" variable and the "for j in..."
        #loop will be broken.
        terminator_found = False
        #If the match is the last one in the "capitalization_word_match_indices" list (the last
        #occurence of the formatting indicator in the document, but the first one processed in the
        #"for" loop):
        if i == len(capitalization_word_match_indices)-1:
            for j in range(capitalization_word_match_indices[i]+2, len(ocr_string)):
                #If the terminator is either a non alphabetic symbol or an empty Braille cell ("u"\u2800""),
                #"terminator_length" is set to 0 in order to include the terminator symbol when updating the
                #"ocr_string".
                if (ocr_string[j] not in (braille_alphabet + contraction_characters) or
                ocr_string[j] == u"\u2800"):
                    index_capitalization_terminator = j
                    terminator_length = 0
                    capitalized_string = (
                    opening_caps_rtf_command +
                     ocr_string[capitalization_word_match_indices[i]+2:index_capitalization_terminator] +
                    closing_caps_rtf_command)
                    ocr_string = (ocr_string[:capitalization_word_match_indices[i]] +
                    capitalized_string + ocr_string[index_capitalization_terminator+terminator_length:])
                    terminator_found = True
                    break
                #If the terminator is the capitalization terminator symbols ("⠠⠄"), "terminator_length" is set to 2
                #in order to skip over the terminator symbols when updating the "ocr_string".
                elif (capitalization_word_match_indices[i] <= len(ocr_string)-3 and
                ocr_string[j:j+2] == "⠠⠄"):
                    index_capitalization_terminator = j
                    terminator_length = 2
                    capitalized_string = (
                    opening_caps_rtf_command +
                    ocr_string[capitalization_word_match_indices[i]+2:index_capitalization_terminator] +
                    closing_caps_rtf_command)
                    ocr_string = (ocr_string[:capitalization_word_match_indices[i]] +
                    capitalized_string + ocr_string[index_capitalization_terminator+terminator_length:])
                    terminator_found = True
                    break
        #If the match isn't the last occurence of the word capitalization indicator, 
        #then the "for" loop below will loop from the character right after the indicator 
        #until the next word capitalization indicator.
        else:
            for k in range(capitalization_word_match_indices[i]+2, capitalization_word_match_indices[i+1]):
                #If the terminator is either a non alphabetic symbol or an empty Braille cell ("u"\u2800""),
                #"terminator_length" is set to 0 in order to include the terminator symbol when updating the
                #"ocr_string".
                if (ocr_string[k] not in (braille_alphabet + contraction_characters) or
                ocr_string[k] == u"\u2800"):
                    index_capitalization_terminator = k
                    terminator_length = 0
                    capitalized_string = (
                    opening_caps_rtf_command +
                    ocr_string[capitalization_word_match_indices[i]+2:index_capitalization_terminator] +
                    closing_caps_rtf_command)
                    ocr_string = (ocr_string[:capitalization_word_match_indices[i]] +
                    capitalized_string + ocr_string[index_capitalization_terminator+terminator_length:])
                    terminator_found = True
                    break
                #If the terminator is the capitalization terminator symbols ("⠠⠄"), "terminator_length" is set to 2
                #in order to skip over the terminator symbols when updating the "ocr_string".
                elif (capitalization_word_match_indices[i] <= len(ocr_string)-3 and
                ocr_string[k:k+2] == "⠠⠄"):
                    index_capitalization_terminator = k
                    terminator_length = 2
                    capitalized_string = (
                    opening_caps_rtf_command +
                    ocr_string[capitalization_word_match_indices[i]+2:index_capitalization_terminator] +
                    closing_caps_rtf_command)
                    ocr_string = (ocr_string[:capitalization_word_match_indices[i]] +
                    capitalized_string + ocr_string[index_capitalization_terminator+terminator_length:])
                    terminator_found = True
                    break

            #In the event that only characters found in the list "braille_alphabet" were
            #encountered in the "for j(or k) in..." loop, then all the characters from the
            #"index ocr_string[capitalization_word_match_indices[i]+1"
            #(following the capitalization symbol) up to the index of the following
            #capitalization symbol must be capitalized. In the case of the first capitalized
            #match analyzed (which is actually the last occurence of the capitalization symbol
            #in the document) the capitalization occurs until the end of the document and
            #"ocr_string[index_capitalization_terminator:]" is not added after
            #the "capitalized_string".
            if terminator_found == False and i == len(capitalization_word_match_indices)-1:
                capitalized_string = (opening_caps_rtf_command +
                ocr_string[capitalization_word_match_indices[i]+2:] +
                closing_caps_rtf_command)
                ocr_string = (ocr_string[:capitalization_word_match_indices[i]] +
                capitalized_string)
            elif terminator_found == False and i != len(capitalization_word_match_indices)-1:
                index_capitalization_terminator = capitalization_word_match_indices[i+1]
                capitalized_string = (opening_caps_rtf_command +
                ocr_string[capitalization_word_match_indices[i]+2:index_capitalization_terminator] +
                closing_caps_rtf_command)
                ocr_string = (ocr_string[:capitalization_word_match_indices[i]] +
                capitalized_string + ocr_string[index_capitalization_terminator:])

    #The following section deals with italics.
    #When the italics passage indicator "⠨⠶" is encountered, italics continues until the
    #italics terminator symbol ("⠨⠄") is met. When assembling the "ocr_string",
    #the text up to the italics match is added, skipping over the two italics passage
    #initiation symbols, the "passage_string" is then inserted, followed by the final
    #portion of the "ocr_string", starting at two characters after the
    #termination symbol (which is two characters in length, hence the
    #ocr_string[index_italics_terminator+2:])
    italics_passage_matches = re.finditer("⠨⠶", ocr_string)
    italics_passage_match_indices = [match.start() for match in italics_passage_matches]
    for i in range(len(italics_passage_match_indices)-1, -1, -1):
        try:
            index_italics_terminator = ocr_string.index("⠨⠄", italics_passage_match_indices[i]+2)
            passage_string = (opening_italics_rtf_command +
            ocr_string[italics_passage_match_indices[i]+2:index_italics_terminator] +
            closing_italics_rtf_command)
            ocr_string = (ocr_string[:italics_passage_match_indices[i]] +
            passage_string + ocr_string[index_italics_terminator+2:])
        #If the user forgot to put the termination symbols "⠨⠄" to close an italics passage
        #or if the OCR misassigned the Braille characters within the termination symbols,
        #these opening italics symbols ("⠨⠶") will be changed to an error message to guide
        #the user in proofreading their text.
        except:
            ocr_string = (ocr_string[:italics_passage_match_indices[i]] +
            "[Transcription note: an italics passage indicator was located here, but no italics terminators were found after it.] " +
            ocr_string[italics_passage_match_indices[i]+2:])


    #When the italics word indicator "⠨⠂" is encountered, italics continues until
    #one of the following are met: an empty Braille cell (u"\u2800") or the italics
    #termination symbol ("⠨⠄"). As the different formatting terminators (u"\u2800", "⠨⠄")
    #have different lengths, it is important to register the length of the terminator,
    #to skip over the correct amount of characters ("terminator_length") when adding to
    #the updated "ocr_string" what comes after the terminator
    #("ocr_string[index_italics_terminator+terminator_length:]").
    italics_word_matches = re.finditer("⠨⠂", ocr_string)
    italics_word_match_indices = [match.start() for match in italics_word_matches]
    for i in range(len(italics_word_match_indices)-1, -1, -1):
        #The "terminator_found" variable is set to its default value of "False" and will
        #be changed to "True" when a character is either an empty Braille cell (u"\u2800")
        #or the italics termination symbol ("⠨⠄"). The index of this character will be
        #stored in the "index_italics_terminator" variable and the "for j in..." loop will be broken.
        terminator_found = False
        #If the match is the last one in the "italics_word_match_indices" list (the last
        #occurrence of the formatting indicator in the document, but the first one processed in the
        #"for" loop):
        if i == len(italics_word_match_indices)-1:
            for j in range(italics_word_match_indices[i]+2, len(ocr_string)):
                if ocr_string[j] == u"\u2800":
                    index_italics_terminator = j
                    terminator_length = 0
                    italicized_string = (
                    opening_italics_rtf_command +
                    ocr_string[italics_word_match_indices[i]+2:index_italics_terminator] +
                    closing_italics_rtf_command)
                    ocr_string = (ocr_string[:italics_word_match_indices[i]] +
                    italicized_string + ocr_string[index_italics_terminator+terminator_length:])
                    terminator_found = True
                    break

                elif (italics_word_match_indices[i] <= len(ocr_string)-3 and
                ocr_string[j:j+2] == "⠨⠄"):
                    index_italics_terminator = j
                    terminator_length = 2
                    italicized_string = (
                    opening_italics_rtf_command +
                    ocr_string[italics_word_match_indices[i]+2:index_italics_terminator] +
                    closing_italics_rtf_command)
                    ocr_string = (ocr_string[:italics_word_match_indices[i]] +
                    italicized_string + ocr_string[index_italics_terminator+terminator_length:])
                    terminator_found = True
                    break
        #If the match isn't the last occurence of the word italics indicator, 
        #then the "for" loop below will loop from the character right after the indicator 
        #until the next word italics indicator.
        else:
            for k in range(italics_word_match_indices[i]+2, italics_word_match_indices[i+1]):
                if ocr_string[k] == u"\u2800":
                    index_italics_terminator = k
                    terminator_length = 0
                    italicized_string = (
                    opening_italics_rtf_command +
                    ocr_string[italics_word_match_indices[i]+2:index_italics_terminator] +
                    closing_italics_rtf_command)
                    ocr_string = (ocr_string[:italics_word_match_indices[i]] +
                    italicized_string + ocr_string[index_italics_terminator+terminator_length:])
                    terminator_found = True
                    break
                elif (italics_word_match_indices[i] <= len(ocr_string)-3 and
                ocr_string[k:k+2] == "⠨⠄"):
                    index_italics_terminator = k
                    terminator_length = 2
                    italicized_string = (
                    opening_italics_rtf_command +
                    ocr_string[italics_word_match_indices[i]+2:index_italics_terminator] +
                    closing_italics_rtf_command)
                    ocr_string = (ocr_string[:italics_word_match_indices[i]] +
                    italicized_string + ocr_string[index_italics_terminator+terminator_length:])
                    terminator_found = True
                    break
        #In the event that no empty Braille cells (u"\u2800") nor italics termination symbols ("⠨⠄")
        #were encountered in the "for j (or k) in..." loop, then all the characters from the index
        #"ocr_string[italics_word_match_indices[i]+2" (following the italics symbol) up to
        #the index of the following italics symbol must be italicized.
        #In the case of the first italicized match analyzed (which is actually the last occurence
        #of the italics symbol in the document) the italics occurs until the end of the document and
        #"ocr_string[index_italics_terminator:]" is not added after the "italicized_string".
        if terminator_found == False and i == len(italics_word_match_indices)-1:
            index_italics_terminator = len(ocr_string)-1
            italicized_string = opening_italics_rtf_command + ocr_string[italics_word_match_indices[i]+2:] + closing_italics_rtf_command
            ocr_string = (ocr_string[:italics_word_match_indices[i]] +
            italicized_string)
        elif terminator_found == False and i != len(italics_word_match_indices)-1:
            index_italics_terminator = italics_word_match_indices[i+1]
            italicized_string = (opening_italics_rtf_command +
            ocr_string[italics_word_match_indices[i]+2:index_italics_terminator] + closing_italics_rtf_command)
            ocr_string = (ocr_string[:italics_word_match_indices[i]] +
            italicized_string + ocr_string[index_italics_terminator:])

    #When the italics symbol indicator "⠨⠆" is encountered, italics is applied only to the following letter.
    italics_symbol_matches = re.finditer("⠨⠆", ocr_string)
    italics_symbol_match_indices = [match.start() for match in italics_symbol_matches]

    for i in range(len(italics_symbol_match_indices)-1, -1, -1):
        #Every RTF opening command except the script one 
        #(which always an opening "{" even for TXT files) 
        #will have any "{" characters replaced by an empty 
        #string when dealing with symbol indicators.
        letter_after_italics_symbol = r"{" + opening_italics_rtf_command.replace("{", "") + ocr_string[italics_symbol_match_indices[i]+2] + "}"
        #If the "⠨⠆" match occurs before the last character in the document, that character is italicized
        #and added to the substring of "ocr_string" up to (but not including) the "⠨⠆".
        if italics_symbol_match_indices[i] == 0 and len(ocr_string) >= 4:
            ocr_string = (letter_after_italics_symbol +
            ocr_string[italics_symbol_match_indices[i]+3:])
        elif italics_symbol_match_indices[i] == len(ocr_string)-3:
            ocr_string = (ocr_string[:italics_symbol_match_indices[i]]
             + letter_after_italics_symbol)
        #If the "⠨⠆" match is located before the last character in the document, the rest of the
        #"ocr_string" after the italicized letter (3 indices away from the "⠨⠆" match)
        #will be added to the updated "ocr_string", after the italicized letter.
        elif italics_symbol_match_indices[i] < len(ocr_string)-3:
            ocr_string = (ocr_string[:italics_symbol_match_indices[i]]
            + letter_after_italics_symbol + ocr_string[italics_symbol_match_indices[i] + 3:])

    #The following section deals with bold.
    #When the bold passage indicator "⠘⠶" is encountered, bold continues until the
    #bold terminator symbol ("⠘⠄") is met. When assembling the "ocr_string",
    #the text up to the bold match is added, skipping over the two bold passage
    #initiation symbols, the "passage_string" is then inserted, followed by the final
    #portion of the "ocr_string", starting at two characters after the
    #termination symbol (which is two characters in length, hence the
    #ocr_string[index_bold_terminator+2:])
    bold_passage_matches = re.finditer("⠘⠶", ocr_string)
    bold_passage_match_indices = [match.start() for match in bold_passage_matches]
    for i in range(len(bold_passage_match_indices)-1, -1, -1):
        try:
            index_bold_terminator = ocr_string.index("⠘⠄", bold_passage_match_indices[i]+2)
            passage_string = (opening_bold_rtf_command +
            ocr_string[bold_passage_match_indices[i]+2:index_bold_terminator] + closing_bold_rtf_command)
            ocr_string = (ocr_string[:bold_passage_match_indices[i]] +
            passage_string + ocr_string[index_bold_terminator+2:])
        #If the user forgot to put the termination symbols "⠘⠄" to close an bold passage or
        #if the OCR misassigned the Braille characters within the termination symbols, these
        #opening bold symbols ("⠘⠶") will be changed to an error message to guide the user in
        #proofreading their text.
        except:
            ocr_string = (ocr_string[:bold_passage_match_indices[i]] +
            "[Transcription note: a bold passage indicator was located here, but no bold terminators were found after it.] " +
            ocr_string[bold_passage_match_indices[i]+2:])


    #When the bold word indicator "⠘⠂" is encountered, bold continues until one of the
    #following are met: an empty Braille cell (u"\u2800") or the bold termination symbol ("⠘⠄").
    #As the different formatting terminators (u"\u2800", "⠘⠄") have different lengths, it is important
    #to register the length of the terminator, to skip over the correct amount of characters
    #("terminator_length") when adding to the updated "ocr_string" what comes after
    #the terminator ("ocr_string[index_bold_terminator+terminator_length:]").
    bold_word_matches = re.finditer("⠘⠂", ocr_string)
    bold_word_match_indices = [match.start() for match in bold_word_matches]
    for i in range(len(bold_word_match_indices)-1, -1, -1):
        #The "terminator_found" variable is set to its default value of "False" and will
        #be changed to "True" when a character is either an empty Braille cell (u"\u2800")
        #or the bold termination symbol ("⠘⠄"). The index of this character will be
        #stored in the "index_bold_terminator" variable and the "for j in..." loop will be broken.
        terminator_found = False
        #If the match is the last one in the "bold_word_match_indices" list (the last
        #occurrence of the formatting indicator in the document, but the first one processed in the
        #"for" loop):
        if i == len(bold_word_match_indices)-1:
            for j in range(bold_word_match_indices[i]+2, len(ocr_string)):
                if ocr_string[j] == u"\u2800":
                    index_bold_terminator = j
                    terminator_length = 0
                    bold_string = (
                    opening_bold_rtf_command +
                    ocr_string[bold_word_match_indices[i]+2:index_bold_terminator] +
                    closing_bold_rtf_command)
                    ocr_string = (ocr_string[:bold_word_match_indices[i]] +
                    bold_string + ocr_string[index_bold_terminator+terminator_length:])
                    terminator_found = True
                    break
                elif (bold_word_match_indices[i] <= len(ocr_string)-3 and
                ocr_string[j:j+2] == "⠘⠄"):
                    index_bold_terminator = j
                    terminator_length = 2
                    bold_string = (
                    opening_bold_rtf_command +
                    ocr_string[bold_word_match_indices[i]+2:index_bold_terminator] +
                    closing_bold_rtf_command)
                    ocr_string = (ocr_string[:bold_word_match_indices[i]] +
                    bold_string + ocr_string[index_bold_terminator+terminator_length:])
                    terminator_found = True
                    break
        #If the match isn't the last occurence of the word bold indicator, 
        #then the "for" loop below will loop from the character right after the indicator 
        #until the next word bold indicator.
        else:
            for k in range(bold_word_match_indices[i]+2, bold_word_match_indices[i+1]):
                if ocr_string[k] == u"\u2800":
                    index_bold_terminator = k
                    terminator_length = 0
                    bold_string = (
                    opening_bold_rtf_command +
                    ocr_string[bold_word_match_indices[i]+2:index_bold_terminator] + closing_bold_rtf_command)
                    ocr_string = (ocr_string[:bold_word_match_indices[i]] +
                    bold_string + ocr_string[index_bold_terminator+terminator_length:])
                    terminator_found = True
                    break
                elif (bold_word_match_indices[i] <= len(ocr_string)-3 and
                ocr_string[k:k+2] == "⠘⠄"):
                    index_bold_terminator = k
                    terminator_length = 2
                    bold_string = (
                    opening_bold_rtf_command +
                    ocr_string[bold_word_match_indices[i]+2:index_bold_terminator] + closing_bold_rtf_command)
                    ocr_string = (ocr_string[:bold_word_match_indices[i]] +
                    bold_string + ocr_string[index_bold_terminator+terminator_length:])
                    terminator_found = True
                    break
        #In the event that no empty Braille cells (u"\u2800") nor bold termination symbols ("⠘⠄")
        #were encountered in the "for j (or k) in..." loop, then all the characters from the index
        #"ocr_string[bold_word_match_indices[i]+2" (following the bold symbol) up to
        #the index of the following bold symbol must be in bold format.
        #In the case of the first bold match analyzed (which is actually the last occurence
        #of the bold symbol in the document) the bold occurs until the end of the document and
        #"ocr_string[index_bold_terminator:]" is not added after the "bold_string".
        if terminator_found == False and i == len(bold_word_match_indices)-1:
            index_bold_terminator = len(ocr_string)-1
            bold_string = opening_bold_rtf_command + ocr_string[bold_word_match_indices[i]+2:] + closing_bold_rtf_command
            ocr_string = (ocr_string[:bold_word_match_indices[i]] +
            bold_string)
        elif terminator_found == False and i != len(bold_word_match_indices)-1:
            index_bold_terminator = bold_word_match_indices[i+1]
            bold_string = (opening_bold_rtf_command +
            ocr_string[bold_word_match_indices[i]+2:index_bold_terminator] + closing_bold_rtf_command)
            ocr_string = (ocr_string[:bold_word_match_indices[i]] +
            bold_string + ocr_string[index_bold_terminator:])

    #When the bold symbol indicator "⠘⠆" is encountered, bold is applied only to the following letter.
    bold_symbol_matches = re.finditer("⠘⠆", ocr_string)
    bold_symbol_match_indices = [match.start() for match in bold_symbol_matches]

    for i in range(len(bold_symbol_match_indices)-1, -1, -1):
        #Every RTF opening command except the script one 
        #(which always an opening "{" even for TXT files) 
        #will have any "{" characters replaced by an empty 
        #string when dealing with symbol indicators.
        letter_after_bold_symbol = r"{" + opening_bold_rtf_command.replace("{", "") + ocr_string[bold_symbol_match_indices[i]+2] + "}"
        #If the "⠘⠆" match occurs before the last character in the document, that character is
        #converted to bold format and added to the substring of "ocr_string" up to
        #(but not including) the "⠘⠆".
        if bold_symbol_match_indices[i] == 0 and len(ocr_string) >= 4:
            ocr_string = (letter_after_bold_symbol +
            ocr_string[bold_symbol_match_indices[i]+3:])
        elif bold_symbol_match_indices[i] == len(ocr_string)-3:
            ocr_string = (ocr_string[:bold_symbol_match_indices[i]]
             + letter_after_bold_symbol)
        #If the "⠘⠆" match is located before the last character in the document, the rest of the
        #"ocr_string" after the bold letter (3 indices away from the "⠘⠆" match)
        #will be added to the updated "ocr_string", after the bold letter.
        elif bold_symbol_match_indices[i] < len(ocr_string)-3:
            ocr_string = (ocr_string[:bold_symbol_match_indices[i]]
            + letter_after_bold_symbol + ocr_string[bold_symbol_match_indices[i] + 3:])


    #The following section deals with underline.
    #When the underline passage indicator "⠸⠶" is encountered, underline continues until the
    #underline terminator symbol ("⠸⠄") is met. When assembling the "ocr_string",
    #the text up to the underline match is added, skipping over the two underline passage
    #initiation symbols, the "passage_string" is then inserted, followed by the final
    #portion of the "ocr_string", starting at two characters after the
    #termination symbol (which is two characters in length, hence the
    #ocr_string[index_underline_terminator+2:])
    underline_passage_matches = re.finditer("⠸⠶", ocr_string)
    underline_passage_match_indices = [match.start() for match in underline_passage_matches]
    for i in range(len(underline_passage_match_indices)-1, -1, -1):
        try:
            index_underline_terminator = ocr_string.index("⠸⠄", underline_passage_match_indices[i]+2)
            passage_string = (opening_underline_rtf_command +
            ocr_string[underline_passage_match_indices[i]+2:index_underline_terminator] + closing_underline_rtf_command)
            ocr_string = (ocr_string[:underline_passage_match_indices[i]] +
            passage_string + ocr_string[index_underline_terminator+2:])
        #If the user forgot to put the termination symbols "⠸⠄" to close an underline passage
        #or if the OCR misassigned the Braille characters within the termination symbols,
        #these opening underline symbols ("⠸⠶") will be changed to an error message to guide
        #the user in proofreading their text.
        except:
            ocr_string = (ocr_string[:underline_passage_match_indices[i]] +
            "[Transcription note: An underline passage indicator was located here, but no underline terminators were found after it.] " +
            ocr_string[underline_passage_match_indices[i]+2:])


    #When the underline word indicator "⠸⠂" is encountered, underline continues until one
    #of the following are met: an empty Braille cell (u"\u2800") or the underline termination
    #symbol ("⠸⠄"). As the different formatting terminators (u"\u2800", "⠸⠄") have different
    #lengths, it is important to register the length of the terminator, to skip over the correct
    #amount of characters ("terminator_length") when adding to the updated "ocr_string"
    #what comes after the terminator ("ocr_string[index_underline_terminator+terminator_length:]").
    underline_word_matches = re.finditer("⠸⠂", ocr_string)
    underline_word_match_indices = [match.start() for match in underline_word_matches]
    for i in range(len(underline_word_match_indices)-1, -1, -1):
        #The "terminator_found" variable is set to its default value of "False" and will
        #be changed to "True" when a character is either an empty Braille cell (u"\u2800")
        #or the underline termination symbol ("⠸⠄"). The index of this character will be
        #stored in the "index_underline_terminator" variable and the "for j in..." loop will be broken.
        terminator_found = False
        #If the match is the last one in the "underline_word_match_indices" list (the last
        #occurrence of the formatting indicator in the document, but the first one processed in the
        #"for" loop):
        if i == len(underline_word_match_indices)-1:
            for j in range(underline_word_match_indices[i]+2, len(ocr_string)):
                if ocr_string[j] == u"\u2800":
                    index_underline_terminator = j
                    terminator_length = 0
                    underline_string = (
                    opening_underline_rtf_command +
                    ocr_string[underline_word_match_indices[i]+2:index_underline_terminator] +
                    closing_underline_rtf_command)
                    ocr_string = (ocr_string[:underline_word_match_indices[i]] +
                    underline_string + ocr_string[index_underline_terminator+terminator_length:])
                    terminator_found = True
                    break
                elif (underline_word_match_indices[i] <= len(ocr_string)-3 and
                ocr_string[j:j+2] == "⠸⠄"):
                    index_underline_terminator = j
                    terminator_length = 2
                    underline_string = (
                    opening_underline_rtf_command +
                    ocr_string[underline_word_match_indices[i]+2:index_underline_terminator] +
                    closing_underline_rtf_command)
                    ocr_string = (ocr_string[:underline_word_match_indices[i]] +
                    underline_string + ocr_string[index_underline_terminator+terminator_length:])
                    terminator_found = True
                    break
        #If the match isn't the last occurence of the underline capitalization indicator, 
        #then the "for" loop below will loop from the character right after the indicator 
        #until the next underline capitalization indicator.
        else:
            for k in range(underline_word_match_indices[i]+2, underline_word_match_indices[i+1]):
                if ocr_string[k] == u"\u2800":
                    index_underline_terminator = k
                    terminator_length = 0
                    underline_string = (
                    opening_underline_rtf_command +
                    ocr_string[underline_word_match_indices[i]+2:index_underline_terminator] +
                    closing_underline_rtf_command)
                    ocr_string = (ocr_string[:underline_word_match_indices[i]] +
                    underline_string + ocr_string[index_underline_terminator+terminator_length:])
                    terminator_found = True
                    break
                elif (underline_word_match_indices[i] <= len(ocr_string)-3 and
                ocr_string[k:k+2] == "⠸⠄"):
                    index_underline_terminator = k
                    terminator_length = 2
                    underline_string = (
                    opening_underline_rtf_command +
                    ocr_string[underline_word_match_indices[i]+2:index_underline_terminator] +
                    closing_underline_rtf_command)
                    ocr_string = (ocr_string[:underline_word_match_indices[i]] +
                    underline_string + ocr_string[index_underline_terminator+terminator_length:])
                    terminator_found = True
                    break
        #In the event that no empty Braille cells (u"\u2800") nor underline termination symbols ("⠸⠄")
        #were encountered in the "for j (or k) in..." loop, then all the characters from the index
        #"ocr_string[underline_word_match_indices[i]+2" (following the underline symbol) up to
        #the index of the following underline symbol must be underlined.
        #In the case of the first underline match analyzed (which is actually the last occurence
        #of the underline symbol in the document) the underline occurs until the end of the document and
        #"ocr_string[index_underline_terminator:]" is not added after the "underline_string".
        if terminator_found == False and i == len(underline_word_match_indices)-1:
            index_underline_terminator = len(ocr_string)-1
            underline_string = opening_underline_rtf_command + ocr_string[underline_word_match_indices[i]+2:] + closing_underline_rtf_command
            ocr_string = (ocr_string[:underline_word_match_indices[i]] +
            underline_string)
        elif terminator_found == False and i != len(underline_word_match_indices)-1:
            index_underline_terminator = underline_word_match_indices[i+1]
            underline_string = (opening_underline_rtf_command +
            ocr_string[underline_word_match_indices[i]+2:index_underline_terminator] + closing_underline_rtf_command)
            ocr_string = (ocr_string[:underline_word_match_indices[i]] +
            underline_string + ocr_string[index_underline_terminator:])

    #When the underline symbol indicator "⠸⠆" is encountered, underline is applied only to the following letter.
    underline_symbol_matches = re.finditer("⠸⠆", ocr_string)
    underline_symbol_match_indices = [match.start() for match in underline_symbol_matches]

    for i in range(len(underline_symbol_match_indices)-1, -1, -1):
        #Every RTF opening command except the script one 
        #(which always an opening "{" even for TXT files) 
        #will have any "{" characters replaced by an empty 
        #string when dealing with symbol indicators.
        letter_after_underline_symbol = r"{" + opening_underline_rtf_command.replace("{", "") + ocr_string[underline_symbol_match_indices[i]+2] + "}"
        #If the "⠸⠆" match occurs before the last character in the document, that character is underlined and added
        #to the substring of "ocr_string" up to (but not including) the "⠸⠆".
        if underline_symbol_match_indices[i] == 0 and len(ocr_string) >= 4:
            ocr_string = (letter_after_underline_symbol +
            ocr_string[underline_symbol_match_indices[i]+3:])
        elif underline_symbol_match_indices[i] == len(ocr_string)-3:
            ocr_string = (ocr_string[:underline_symbol_match_indices[i]]
             + letter_after_underline_symbol)
        #If the "⠸⠆" match is located before the last character in the document, the rest of the
        #"ocr_string" after the underline letter (3 indices away from the "⠸⠆" match)
        #will be added to the updated "ocr_string", after the underline letter.
        elif underline_symbol_match_indices[i] < len(ocr_string)-3:
            ocr_string = (ocr_string[:underline_symbol_match_indices[i]]
            + letter_after_underline_symbol + ocr_string[underline_symbol_match_indices[i] + 3:])


    #The following section deals with script (which maps to the rtf command "\fs56" that
    #increases the font size to 56 points. This could be useful for titles and the user
    #could customize the default font settings associated with the script typeform).
    #When the script passage indicator "⠈⠶" is encountered, script continues until the
    #script terminator symbol ("⠈⠄") is met. When assembling the "ocr_string",
    #the text up to the script match is added, skipping over the two script passage
    #initiation symbols, the "passage_string" is then inserted, followed by the final
    #portion of the "ocr_string", starting at two characters after the
    #termination symbol (which is two characters in length, hence the
    #ocr_string[index_script_terminator+2:])
    script_passage_matches = re.finditer("⠈⠶", ocr_string)
    script_passage_match_indices = [match.start() for match in script_passage_matches]
    for i in range(len(script_passage_match_indices)-1, -1, -1):
        try:
            index_script_terminator = ocr_string.index("⠈⠄", script_passage_match_indices[i]+2)
            passage_string = (opening_script_rtf_command +
            ocr_string[script_passage_match_indices[i]+2:index_script_terminator] + "}")
            ocr_string = (ocr_string[:script_passage_match_indices[i]] +
            passage_string + ocr_string[index_script_terminator+2:])
        #If the user forgot to put the termination symbols "⠈⠄" to close an script passage
        #or if the OCR misassigned the Braille characters within the termination symbols,
        #these opening script symbols ("⠈⠶") will be changed to an error message to guide
        #the user in proofreading their text.
        except:
            ocr_string = (ocr_string[:script_passage_match_indices[i]] +
            "[Transcription note: a script passage indicator was located here, but no script terminators were found after it.] " +
            ocr_string[script_passage_match_indices[i]+2:])

    #When the script word indicator "⠈⠂" is encountered, script continues until one of
    #the following are met: an empty Braille cell (u"\u2800") or the script termination
    #symbol ("⠈⠄"). As the different formatting terminators (u"\u2800", "⠈⠄") have different
    #lengths, it is important to register the length of the terminator, to skip over the
    #correct amount of characters ("terminator_length") when adding to the updated
    #"ocr_string" what comes after the terminator
    #("ocr_string[index_script_terminator+terminator_length:]").
    script_word_matches = re.finditer("⠈⠂", ocr_string)
    script_word_match_indices = [match.start() for match in script_word_matches]
    for i in range(len(script_word_match_indices)-1, -1, -1):
        #The "terminator_found" variable is set to its default value of "False" and will
        #be changed to "True" when a character is either an empty Braille cell (u"\u2800")
        #or the script termination symbol ("⠈⠄"). The index of this character will be
        #stored in the "index_script_terminator" variable and the "for j in..." loop will be broken.
        terminator_found = False
        #If the match is the last one in the "script_word_match_indices" list (the last
        #occurrence of the formatting indicator in the document, but the first one processed in the
        #"for" loop):
        if i == len(script_word_match_indices)-1:
            for j in range(script_word_match_indices[i]+2, len(ocr_string)):
                if ocr_string[j] == u"\u2800":
                    index_script_terminator = j
                    terminator_length = 0
                    script_string = (
                    opening_script_rtf_command +
                    ocr_string[script_word_match_indices[i]+2:index_script_terminator] + "}")
                    ocr_string = (ocr_string[:script_word_match_indices[i]] +
                    script_string + ocr_string[index_script_terminator+terminator_length:])
                    terminator_found = True
                    break
                elif (script_word_match_indices[i] <= len(ocr_string)-3 and
                ocr_string[j:j+2] == "⠈⠄"):
                    index_script_terminator = j
                    terminator_length = 2
                    script_string = (
                    opening_script_rtf_command +
                    ocr_string[script_word_match_indices[i]+2:index_script_terminator] + "}")
                    ocr_string = (ocr_string[:script_word_match_indices[i]] +
                    script_string + ocr_string[index_script_terminator+terminator_length:])
                    terminator_found = True
                    break
        #If the match isn't the last occurence of the word script indicator, 
        #then the "for" loop below will loop from the character right after the indicator 
        #until the next word script indicator.
        else:
            for k in range(script_word_match_indices[i]+2, script_word_match_indices[i+1]):
                if ocr_string[k] == u"\u2800":
                    index_script_terminator = k
                    terminator_length = 0
                    script_string = (
                    opening_script_rtf_command +
                    ocr_string[script_word_match_indices[i]+2:index_script_terminator] + "}")
                    ocr_string = (ocr_string[:script_word_match_indices[i]] +
                    script_string + ocr_string[index_script_terminator+terminator_length:])
                    terminator_found = True
                    break
                elif (script_word_match_indices[i] <= len(ocr_string)-3 and
                ocr_string[k:k+2] == "⠈⠄"):
                    index_script_terminator = k
                    terminator_length = 2
                    script_string = (
                    opening_script_rtf_command +
                    ocr_string[script_word_match_indices[i]+2:index_script_terminator] + "}")
                    ocr_string = (ocr_string[:script_word_match_indices[i]] +
                    script_string + ocr_string[index_script_terminator+terminator_length:])
                    terminator_found = True
                    break
        #In the event that no empty Braille cells (u"\u2800") nor script termination symbols ("⠈⠄")
        #were encountered in the "for j (or k) in..." loop, then all the characters from the index
        #"ocr_string[script_word_match_indices[i]+2" (following the script symbol) up to
        #the index of the following script symbol must be in script format.
        #In the case of the first script match analyzed (which is actually the last occurence
        #of the script symbol in the document) the script occurs until the end of the document and
        #"ocr_string[index_script_terminator:]" is not added after the "script_string".
        if terminator_found == False and i == len(script_word_match_indices)-1:
            index_script_terminator = len(ocr_string)-1
            script_string = opening_script_rtf_command + ocr_string[script_word_match_indices[i]+2:] + "}"
            ocr_string = (ocr_string[:script_word_match_indices[i]] +
            script_string)
        elif terminator_found == False and i != len(script_word_match_indices)-1:
            index_script_terminator = script_word_match_indices[i+1]
            script_string = (opening_script_rtf_command +
            ocr_string[script_word_match_indices[i]+2:index_script_terminator] + "}")
            ocr_string = (ocr_string[:script_word_match_indices[i]] +
            script_string + ocr_string[index_script_terminator:])

    #When the script symbol indicator "⠈⠆" is encountered, script is applied only to the following letter.
    script_symbol_matches = re.finditer("⠈⠆", ocr_string)
    script_symbol_match_indices = [match.start() for match in script_symbol_matches]

    for i in range(len(script_symbol_match_indices)-1, -1, -1):
        letter_after_script_symbol = opening_script_rtf_command + ocr_string[script_symbol_match_indices[i]+2] + "}"
        #If the "⠈⠆" match occurs before the last character in the document, that character is converted
        #to script format and added to the substring of "ocr_string" up to (but not including) the "⠈⠆".
        if script_symbol_match_indices[i] == 0 and len(ocr_string) >= 4:
            ocr_string = letter_after_script_symbol + ocr_string[script_symbol_match_indices[i]+3:]
        elif script_symbol_match_indices[i] == len(ocr_string)-3:
            ocr_string = (ocr_string[:script_symbol_match_indices[i]]
             + letter_after_script_symbol)
        #If the "⠈⠆" match is located before the last character in the document, the rest of the
        #"ocr_string" after the script letter (3 indices away from the "⠈⠆" match)
        #will be added to the updated "ocr_string", after the script letter.
        elif script_symbol_match_indices[i] < len(ocr_string)-3:
            ocr_string = (ocr_string[:script_symbol_match_indices[i]]
            + letter_after_script_symbol + ocr_string[script_symbol_match_indices[i] + 3:])

    return ocr_string

#The "deal_with_numeric_indicators()" function will transcribe 
#the digits following a numeric mode indicator ("⠼").
def deal_with_numeric_indicators(
    decimal_point_braille_character_list,
    numeric_fraction_line_braille_character_list,
    ocr_string,
    current_braille_mode,
    thousandths_separator_braille_character_list = None):
    #If in coding mode, we do not want thousandths separators, as otherwise 
    #something like "⠼⠉⠂⠊⠝⠊⠝⠊⠝" would read "2,9ninin" instead of "2,ininin".
    if current_braille_mode == coding_braille_mode_string:
        
        #The following section deals with numerals, which are transcribed on a one-to-one basis
        #based on their a-j Braille equivalents. This section, along with the grade I section
        #above, needs to be carried out before doing any other changes to the document, to avoid mixups.
        numeral_characters = {
            "⠁":"1", "⠃":"2", "⠉":"3", "⠙":"4", "⠑":"5",
            "⠋":"6", "⠛":"7", "⠓":"8", "⠊":"9", "⠚":"0",
            decimal_point_braille_character_list[0]: decimal_point_braille_character_list[1], 
            numeric_fraction_line_braille_character_list[0]:numeric_fraction_line_braille_character_list[1]
        }
        #When the numeric indicator "⠼" is encountered, transcription of the numerals continue as long as
        #the following characters are encountered: the Braille characters for letters "a" to "j",
        #commas "⠂", periods "⠲" (or decimal points or computer dots) and fraction lines "⡈".
        mapping_table_numerals = ocr_string.maketrans(numeral_characters)
        numeric_symbol_matches = re.finditer("⠼", ocr_string)
        numeric_symbol_match_indices = [match.start() for match in numeric_symbol_matches]
    
        list_of_numeral_characters = ["⠁", "⠃", "⠉", "⠙", "⠑", "⠋", "⠛", "⠓", "⠊", "⠚", 
            decimal_point_braille_character_list[0], numeric_fraction_line_braille_character_list[0]]
    else:
        #The following section deals with numerals, which are transcribed on a one-to-one basis
        #based on their a-j Braille equivalents. This section, along with the grade I section
        #above, needs to be carried out before doing any other changes to the document, to avoid mixups.
        numeral_characters = {
            "⠁":"1", "⠃":"2", "⠉":"3", "⠙":"4", "⠑":"5",
            "⠋":"6", "⠛":"7", "⠓":"8", "⠊":"9", "⠚":"0",
            decimal_point_braille_character_list[0]: decimal_point_braille_character_list[1], 
            numeric_fraction_line_braille_character_list[0]:numeric_fraction_line_braille_character_list[1],
            thousandths_separator_braille_character_list[0]:thousandths_separator_braille_character_list[1]
        }
        #When the numeric indicator "⠼" is encountered, transcription of the numerals continue as long as
        #the following characters are encountered: the Braille characters for letters "a" to "j",
        #commas "⠂", periods "⠲" (or decimal points or computer dots) and fraction lines "⡈".
        mapping_table_numerals = ocr_string.maketrans(numeral_characters)
        numeric_symbol_matches = re.finditer("⠼", ocr_string)
        numeric_symbol_match_indices = [match.start() for match in numeric_symbol_matches]
        
        list_of_numeral_characters = ["⠁", "⠃", "⠉", "⠙", "⠑", "⠋", "⠛", "⠓", "⠊", "⠚", 
            decimal_point_braille_character_list[0], numeric_fraction_line_braille_character_list[0], 
            thousandths_separator_braille_character_list[0]]
    #Looping through the "numeric_symbol_match_indices" list in reverse order, as some numeric symbols "⠼"
    #will be removed as the Braille digits are converted to the printed numbers. This way, we avoid staggering
    #the indices.
    for i in range(len(numeric_symbol_match_indices)-1, -1, -1):
        #The "terminator_found" variable is set to its default value of "False" and will
        #be changed to "True" when a character does not match one found in the "list_of_numeral_characters".
        #The index of this character will be stored in the "index_numeral_terminator" variable and the "for j in..."
        #loop will be broken. Since the character at the "index_numeral_terminator" is relevant and needs to
        #be maintained in the updated "ocr_string", nothing is added to it when adding the
        #remainder of the string after the hit ("ocr_string[index_numeral_terminator:]"), as
        #opposed to some grade I examples above which had superfluous Braille terminator characters "⠰⠄"
        #that needed to be skipped over by adding +2 to the index of the terminator.
        terminator_found = False
        #The first numeric symbol match screened is actually the last one found in the document
        #(to prevent staggering indices when removing the numeric indicator symbols "⠼"),
        #when i equals the last index in the list "numeric_symbol_match_indices".
        if i == len(numeric_symbol_match_indices)-1:
            for j in range(numeric_symbol_match_indices[i]+1, len(ocr_string)):
                if ocr_string[j] not in list_of_numeral_characters:
                    index_numeral_terminator = j
                    numeral_string = (
                    ocr_string[numeric_symbol_match_indices[i]+1:index_numeral_terminator]
                    .translate(mapping_table_numerals))
                    ocr_string = (ocr_string[:numeric_symbol_match_indices[i]] +
                    numeral_string + ocr_string[index_numeral_terminator:])
                    terminator_found = True
                    break
        #If the match isn't the last occurence of the numeric symbol indicator, 
        #then the "for" loop below will loop from the character right after the indicator 
        #until the next numeric symbol indicator.
        else:
            for k in range(numeric_symbol_match_indices[i]+1, numeric_symbol_match_indices[i+1]):
                if ocr_string[k] not in list_of_numeral_characters:
                    index_numeral_terminator = k
                    numeral_string = (
                    ocr_string[numeric_symbol_match_indices[i]+1:index_numeral_terminator]
                    .translate(mapping_table_numerals))
                    ocr_string = (ocr_string[:numeric_symbol_match_indices[i]] +
                    numeral_string + ocr_string[index_numeral_terminator:])
                    terminator_found = True
                    break

        #In the event that only characters found in the list "list_of_numeral_characters" were
        #encountered in the "for j (or k) in..." loop, then all the characters from the index
        #ocr_string[numeric_symbol_match_indices[i]+1 (following the numeric symbol)
        #up to the index of the following numeric symbol will be converted to numbers. In the
        #case of the first numeric match analyzed (which is actually the last occurence of
        #the numeric symbol in the document) the transcription to numbers occurs until the
        #end of the document and "ocr_string[index_numeral_terminator:]" is not
        #added after the "numeral_string".
        if terminator_found == False and i == len(numeric_symbol_match_indices)-1:
            numeral_string = (ocr_string[numeric_symbol_match_indices[i]+1:]
            .translate(mapping_table_numerals))
            ocr_string = (ocr_string[:numeric_symbol_match_indices[i]] +
            numeral_string)
        elif terminator_found == False and i != len(numeric_symbol_match_indices)-1:
            index_numeral_terminator = numeric_symbol_match_indices[i+1]
            numeral_string = (ocr_string[numeric_symbol_match_indices[i]+1:index_numeral_terminator]
            .translate(mapping_table_numerals))
            ocr_string = (ocr_string[:numeric_symbol_match_indices[i]] +
            numeral_string + ocr_string[index_numeral_terminator:])    
    return ocr_string

#The "transcribe_grade_I_braille()" function will transcribe the 
#Braille characters into printed form and return the corresponding 
#string.
def transcribe_grade_I_braille(
    uppercase_prefix_braille_character,
    decimal_point_braille_character_list,
    thousandths_separator_braille_character_list,
    numeric_fraction_line_braille_character_list,
    braille_character_list,
    ocr_string,
    language_string_lowercased,
    ocr_output_file_format,
    rtf_prolog_text,
    italics_opening_rtf_command_in_braille,
    italics_closing_rtf_command_in_braille,
    caps_opening_rtf_command_in_braille,
    caps_closing_rtf_command_in_braille,
    bold_opening_rtf_command_in_braille,
    bold_closing_rtf_command_in_braille,
    underline_opening_rtf_command_in_braille,
    underline_closing_rtf_command_in_braille,
    smallcaps_opening_rtf_command_in_braille,
    smallcaps_closing_rtf_command_in_braille,
    line_break_rtf_command_in_braille,
    paragraph_break_rtf_command_in_braille,
    page_break_rtf_command_in_braille,
    section_break_rtf_command_in_braille,
    subscript_rtf_command_in_braille,
    superscript_rtf_command_in_braille,
    tab_rtf_command_in_braille,
    left_alignment_rtf_command_in_braille,
    right_alignement_rtf_command_in_braille,
    centered_alignment_rtf_command_in_braille,
    justified_alignment_rtf_command_in_braille,
    do_not_split_this_paragraph_rtf_command_in_braille,
    current_braille_mode,
):
    #The function "process_braille_typeform_indicators()" will turn the English Braille 
    #italics, bold, underline indicators into their respective RTF commands. 
    #It will also deal with the capitalization passage and word indicators.
    #the capitalization symbol indicators will be dealt with in the  
    #"handle_braille_capitalization_symbols()" function.   
    
    #This needs to happen before transcribing the characters from the "braille_character_list"
    #into print form, as the second character of the Bold word typeform indicator ("⠘⠂") 
    #corresponds to a comma ("⠂").
    if language_string_lowercased == "english":        
        ocr_string = process_braille_typeform_indicators(
            ocr_string, 
            ocr_output_file_format,
            rtf_prolog_text)
    
    #The typeform RTF commands (e.g., r"⠸⠡⠊['⠀']?") will be located using the "re.finditer()" 
    #method and will be sliced out to replace them with the character style RTF commands. 
    #When assembling the "ocr_string", the text up to the typeform RTF command 
    #will be added. The character style RTF command is then inserted, followed 
    #by the final portion of the "ocr_string", starting at a number of characters
    #corresponding to the length of the typeform RTF command that was sliced out 
    #passed its index in the string before modifications. The changes are made 
    #in reverse order to prevent indexing issues.
   
    #This takes place regardless of the language, as the user 
    #might have used Braille-encoded RTF commands (e.g., r"⠸⠡⠊['⠀']?").
    
    #Also, this is done with the Braille RTF commands (e.g., r"⠸⠡⠊" instead of r"\i")
    #because upon processing the Braile typeform indicators in the function 
    #"process_braille_typeform_indicators()", some r"\i" would be created in 
    #the character style RTF commands, which would interfere with this task.
    #It also needs to happen before calling the "deal_with_numeric_indicators()"
    #function, as we are looking for the closing RTF zero in Braille ("⠼⠚").
   
    #\cs4: Italics Character Style
    #\cs5: Caps Character Style
    #\cs6: Bold Character Style
    #\cs7: Underline Character Style
    #\cs8: Script Braille Formatting Indicator Character Style
    #\cs9: Smallcaps Character Style
    for opening_rtf_command, closing_rtf_command, character_style_index in [[italics_opening_rtf_command_in_braille, italics_closing_rtf_command_in_braille, 4], [caps_opening_rtf_command_in_braille, caps_closing_rtf_command_in_braille, 5], [bold_opening_rtf_command_in_braille, bold_closing_rtf_command_in_braille, 6], [underline_opening_rtf_command_in_braille, underline_closing_rtf_command_in_braille, 7], [smallcaps_opening_rtf_command_in_braille, smallcaps_closing_rtf_command_in_braille, 9]]:
        ocr_string = apply_character_styles_to_i_caps_b_ul_scaps(
            ocr_string, 
            opening_rtf_command,
            closing_rtf_command,
            character_style_index,
            rtf_prolog_text) 
    
    #The following Braille RTF commands are changed to their transcribed form. 
    #This needs to happen before transcribing the characters from the "braille_character_list"
    #into print form, as the Braille alphabet in other languages might not line up with the 
    #Braille strings encoded in the variables in "nested_list_of_Braille_and_printed_RTF_formatting_commands".
    #As an optional space was captured in the RTF regex patterns (e.g., "⠸⠡⠏⠜['⠀']?") then a space is included 
    #after the printed commands to avoid eating up a space.
    nested_list_of_Braille_and_printed_RTF_formatting_commands = [
        [line_break_rtf_command_in_braille, r"\\line "],
        [paragraph_break_rtf_command_in_braille, r"\\par "],
        [page_break_rtf_command_in_braille, r"\\page "],
        [section_break_rtf_command_in_braille, r"\\sbkpage "],
        [subscript_rtf_command_in_braille, r"\\sub "],
        [superscript_rtf_command_in_braille, r"\\super "],
        [tab_rtf_command_in_braille, r"\\tab "],
        [left_alignment_rtf_command_in_braille, r"\\ql "],
        [right_alignement_rtf_command_in_braille, r"\\qr "],
        [centered_alignment_rtf_command_in_braille, r"\\qc "],
        [justified_alignment_rtf_command_in_braille, r"\\qj "],
        [do_not_split_this_paragraph_rtf_command_in_braille, r"\\keepn "],
    ]
    for braille_string, printed_string in nested_list_of_Braille_and_printed_RTF_formatting_commands:
        ocr_string = re.sub(braille_string, printed_string, ocr_string)
     
    #The "deal_with_numeric_indicators()" function will transcribe 
    #the digits following a numeric mode indicator ("⠼"). This needs 
    #to be done before transcribing the characters from the "braille_character_list"
    #into print form, as "⠌" Braille characters would otherwise be changed to "st"
    #when the extended grade I mode is used.
    ocr_string = deal_with_numeric_indicators(decimal_point_braille_character_list,
        numeric_fraction_line_braille_character_list,
        ocr_string,
        current_braille_mode,
        thousandths_separator_braille_character_list)

    #The Braille characters present at the index zero of the sublists in the 
    #nested list "braille_character_list" will be changed for their transcribed 
    #counterparts at index one.
    for element in braille_character_list:
        ocr_string = re.sub(element[0], element[1], ocr_string)
   
    #When the capitalization symbol indicator "⠠" is encountered, capitalization is
    #applied only to the following letter. In this case, as capitalized letters begin
    #every sentence and are thus so common, the ".upper()" method is applied to the letter
    #instead of framing it with the RTF commands 'r"\caps"' and 'r"\caps0⠀"'. This
    #step is done once all of the indicators for capitalization passages ("⠠⠠⠠") and
    #words ("⠠⠠") have been dealt with.
    ocr_string = handle_braille_capitalization_symbols(ocr_string, uppercase_prefix_braille_character)

    #Any empty Braille cells u"\u2800" will be changed for spaces.
    ocr_string = ocr_string.replace("⠀", " ")

    return ocr_string

#The "transcribe_grade_I_braille_coding_mode()" function will transcribe the 
#Braille characters into printed form when in coding mode and return the 
#corresponding string.
def transcribe_grade_I_braille_coding_mode(
    uppercase_prefix_braille_character,
    decimal_point_braille_character_list,
    numeric_fraction_line_braille_character_list,
    new_line_braille_character, 
    tab_braille_character,
    number_of_spaces_for_tabs,
    braille_character_list,
    ocr_string,
    current_braille_mode):

    #The "deal_with_numeric_indicators()" function will transcribe 
    #the digits following a numeric mode indicator ("⠼"). This needs 
    #to be done before transcribing the characters from the "braille_character_list"
    #into print form, as "⠌" Braille characters would otherwise be changed to "st"
    #when the extended grade I mode is used.
    ocr_string = deal_with_numeric_indicators(decimal_point_braille_character_list,
        numeric_fraction_line_braille_character_list,
        ocr_string,
        current_braille_mode)

    #The Braille characters present at the index zero of the sublists in the 
    #nested list "braille_character_list" will be changed for their transcribed 
    #counterparts at index one.
    for element in braille_character_list:
        ocr_string = re.sub(element[0], element[1], ocr_string)
   
    #When the capitalization symbol indicator "⠠" is encountered, capitalization is
    #applied only to the following letter. In this case, as capitalized letters begin
    #every sentence and are thus so common, the ".upper()" method is applied to the letter
    #instead of framing it with the RTF commands 'r"\caps"' and 'r"\caps0⠀"'. This
    #step is done once all of the indicators for capitalization passages ("⠠⠠⠠") and
    #words ("⠠⠠") have been dealt with.
    ocr_string = handle_braille_capitalization_symbols(ocr_string, uppercase_prefix_braille_character)

    #Any empty Braille cells u"\u2800" will be changed for spaces and sequences of two 
    #or more successive spaces in the resulting string will be changed for a single space.
    
    #This needs to be done before introducing spaces in place of "tab" Braille characters,
    #so as to preserve indentation (successive spaces for indentations would otherwise 
    #be removed in this step).
    ocr_string = re.sub(r"[' ']{2,}", " ", ocr_string.replace("⠀", " "))
    
    #Replace "new_line_braille_character" with carriage returns (r"\n").
    #**IMPORTANT** The new line Braille character should not be found 
    #within the tab Braille character, or else instances of the former 
    #in the latter would automatically be changed to carriage returns 
    #(r"\n"), as the code deals with line breaks before tabs. This 
    #won't happen with the default values though, as they are 
    #both one caracter long and different:
    #    "New Line Braille Character":"⠸"
    #    "Tab Braille Character":"⠳"
    ocr_string = re.sub(new_line_braille_character, r"\n", ocr_string)

    #Any spaces after a carriage return (r"\n") will be removed 
    #so as to avoid indentation issues in Python code. This needs 
    #to be done before changing the tabs to spaces, because these 
    #would be removed if they were after a carriage return.
    ocr_string = re.sub(r"\n[ ]+", r"\n", ocr_string)

    #Replace tab Braille characters for a total of "number_of_spaces_for_tabs" spaces.
    ocr_string = re.sub(tab_braille_character, " "*number_of_spaces_for_tabs, ocr_string)
    
    return ocr_string

#If the current key "key_string" is absent from the Braille JSON dictionary,
#then the code will exit the application while printing the "missing_key_string" 
#on-screen, otherwise its value will be returned.

#When checking for duplicate Braille character labels, the formatting elements such 
#as the opening and closing bold typeform indicators also need to be included, which 
#are stored in the list "braille_formatting_elements_list".
def get_value_from_braille_json_dictionary_nested_dictionary(
braille_json_dictionary_nested_dictionary, 
key_string, 
braille_formatting_elements_list,
current_braille_mode
):
    if key_string in braille_json_dictionary_nested_dictionary:
        value_string = braille_json_dictionary_nested_dictionary[key_string]
        #We do not want to append the value of the number 
        #of spaces that will replace tab characters, as it 
        #would be an integer and not a string.
        if isinstance(value_string, str):
            braille_formatting_elements_list.append(value_string)
        return value_string, braille_formatting_elements_list
    else:
        #The function "get_terminal_dimensions()" will return the number of columns 
        #and rows in the console, to allow to properly format the text and dividers.
        columns, lines = get_terminal_dimensions()
        
        missing_key_string = "\n" + textwrap.fill(f"Please add the '{key_string}' key to the '{current_braille_mode + ".json"}' JSON file and launch the application again (see the README file for more details on the JSON files).", width=columns) + "\n"     

        print(missing_key_string)
        input(press_any_key_string)
        sys.exit(1) 

#The function "check_braille_formatting_elements_list_for_ambiguities()" will check if 
#some values within "braille_formatting_elements_list" are found within other elements 
#in this list, which could lead to to substitutions within RTF commands. It will provide 
#all of the pairs of ambiguous formatting elements to the user so that they could fix 
#the Braille JSON file.
def check_braille_formatting_elements_list_for_ambiguities(braille_formatting_elements_list, current_braille_mode):
    set_of_ambiguous_braille_formatting_elements = set()
    for element_under_investigation in braille_formatting_elements_list:
        for element in braille_formatting_elements_list:
            #The condition '"⠼⠚" not in element' is to avoid having elements flagged as ambiguous 
            #if they are opening and closing RTF commands such as the Braille versions of "\i" and "\i0",
            #where "⠼⠚" means 0.
            if element_under_investigation != element and element_under_investigation in element and "⠼⠚" not in element:
                set_of_ambiguous_braille_formatting_elements.add((element_under_investigation, element))
    if set_of_ambiguous_braille_formatting_elements:
        #The function "get_terminal_dimensions()" will return the number of columns 
        #and rows in the console, to allow to properly format the text and dividers.
        columns, lines = get_terminal_dimensions()
        
        missing_key_string = "\n" + textwrap.fill(f"The following pairs of keys in the \"{current_braille_mode + ".json"}\" JSON file are ambiguous, in that one of them is found in the other, which could lead to substitutions within RTF commands. Please correct these ambiguities in the JSON file and launch the application again (see the README file for more details on the JSON files).", width=columns) + "\n"     

        print(missing_key_string)

        for element in set_of_ambiguous_braille_formatting_elements:
            print(f"\"{element}\"")

        input(press_any_key_string)
        sys.exit(1)    


#The function "get_braille_json_data()" will create a Braille JSON
#file corresponding to the current Braille mode if it is absent from 
#the root folder, and open it to retrieve the Braille JSON dictionary 
#and language string that is the key to the nested JSON dictionary 
#containing the formatting and Braille character list data.
def get_braille_json_data(current_braille_mode):        

    if current_braille_mode == grade_I_braille_mode_string:
        braille_json_dictionary_path = grade_I_braille_mode_json_dictionary_path
        default_braille_json_dictionary = grade_I_braille_mode_default_json_dictionary
    elif current_braille_mode == extended_grade_I_braille_mode_string:
        braille_json_dictionary_path = extended_grade_I_braille_mode_json_dictionary_path
        default_braille_json_dictionary = extended_grade_I_braille_mode_default_json_dictionary
    elif current_braille_mode == coding_braille_mode_string:
        braille_json_dictionary_path = coding_braille_mode_json_dictionary_path
        default_braille_json_dictionary = coding_braille_mode_default_json_dictionary
        
    #If the Braille JSON file doesn't already exist, then it
    #will be created from the corresponding default data.
    
    #The "load_json_file()" function will create a JSON file if 
    #one isn't already there or of it is not properly formed.
    braille_json_dictionary = load_json_file(braille_json_dictionary_path, default_braille_json_dictionary)
    language_string_lowercased = list(braille_json_dictionary.keys())[0].lower()
    
    return braille_json_dictionary, language_string_lowercased


#The function "get_list_average_and_standard_deviation()" will return 
#the average and standard deviation for a list of numbers.
def get_list_average_and_standard_deviation(list_of_numbers):

    len_list_of_numbers = len(list_of_numbers)
    list_average = sum(list_of_numbers)/len_list_of_numbers

    sum_of_squares_of_difference_to_average = 0
    for number in list_of_numbers:
        sum_of_squares_of_difference_to_average += math.pow((number - list_average), 2)
    
    list_standard_deviation = math.sqrt(sum_of_squares_of_difference_to_average/len_list_of_numbers)
    
    return list_average, list_standard_deviation


#The "perform_ocr_on_scans()" function will process the Braille writing
#scans placed in the "Scans" folder and output a digitized file (RTF, TXT or code file).
def perform_ocr_on_scans(json_settings_dictionary, json_default_settings_dictionary):
    #===================================================================================
    #SEGMENTATION CODE
    #===================================================================================
    #The function "get_terminal_dimensions()" will return the number of columns 
    #and rows in the console, to allow to properly format the text and dividers.
    columns, lines = get_terminal_dimensions()

    #If either the "Scans" subfolder is missing, or if it doesn't contain any JPEG scans,
    #then the folder will be created if needed and the code will exit the application while 
    #printing the "missing_scans_string" on-screen.
    missing_scans_string = "\n" + textwrap.fill("Please add one or more JPEG scans in the 'Scans' subfolder of the BrailleReader folder and launch the application again.", width=columns) + "\n"     

    if not os.path.exists(scans_folder_path):
        os.mkdir(scans_folder_path) 
        print(missing_scans_string)
        input(press_any_key_string)
        sys.exit(1)

    #The function "get_user_settings()" will retrieve the current settings from the 
    #"json_settings_dictionary" and store them into some variables that will be returned.
    #If any of these values are invalid, the default setting found in the dictionary 
    #"json_default_settings_dictionary" will be used instead.
    (
        scan_dpi,
        brightness_level,
        contrast_level,
        paper_color_filter_threshold,
        current_US_Letter_or_A4_format_string,
        braille_cell_line_pixel_width,
        braille_cell_line_color_rgb_tuple_string,
        page_numbers_text_color_rgb_tuple_string,
        number_of_standard_deviations_for_detecting_dots,
        generate_notebook_pages_in_duplex_mode,
        number_of_pages,
        starting_page_number,
        do_write_page_numbers,
        page_numbers_font_size,
        page_numbers_font,
        is_A4_format_selected,
        template_pixel_width_at_300_dpi,
        template_pixel_height_at_300_dpi,
        scan_dpi_correction_factor,
        bottom_y_coordinate_for_scanning_for_black_squares,
        pdf_quality_percentage,
        ocr_output_file_format, 
        is_auto_collate_mode_on,
        current_braille_mode
    ) = (
        get_user_settings(json_settings_dictionary, 
        json_default_settings_dictionary))

    #=======================================================================================================
    #GATHERING SCAN IMAGE FILES AND DEALING WITH PAGE INTERLEAVING WHEN SCANNED IN SIMPLEX MODE
    #=======================================================================================================
    OCR_text_file_name = None
        
    #The list "JPEG_file_name" is populated with the paths for the scan images,
    #intercalating the back pages after the front pages (if applicable).
    JPEG_file_names = []
    
    #If the JPEG files were scanned in simplex mode ("is_auto_collate_mode_on == True"), then 
    #the user has first scanned the right-hand pages, retrieved the stack of pages 
    #and has then scanned the left-hand pages, where the first scanned left-hand 
    #page is the flip side of the last scanned right-hand page. As such, after 
    #sorting the JPEG file names in ascending order, the pages need to be interleaved 
    #by the code in order to generate OCR predictions in the same order than the 
    #pages were originally handwritten.
    if is_auto_collate_mode_on:
        
        #The list "JPEG_file_names" is populated with the ".jpg" file names in
        #the "Training&Validation Data" folder.The list is sorted in ascending order 
        #using the key provided by the function "return_file_name_suffix_integer()",
        #which returns the integer-casted value of the sequence of one or more digits 
        #preceding the ".jpg" file extension, or zero if there are no such sequences
        #in the file name. This will allow the "sorted()" method to sort padded 
        #(e.g., "my_file-0001.jpg") or non-padded (e.g., "my_file-1") file names,
        #provided that the numbering pattern is uniform throughout the files.
        #This will prevent "my_file-10.jpg" from appearing before "my_file-2.jpg"
        #in the sorted list.
        front_JPEG_file_names = ([file_name for file_name in sorted(os.listdir(os.path.join(cwd,
        scans_folder_name)), key=return_file_name_suffix_integer) if (file_name[:4].lower()!="back" and file_name[-4:] == ".jpg")])

        #The code is generating cropped character images from the image files listed
        #in the "JPEG_file_names" list and store them in an image folder. These cropped
        #character images will be deleted further on in the code (see comments below)
        #and the image folder name is extracted from the first image name in the
        #"JPEG_file_names" list, including all characters up to the last hyphen
        #(e.g. "Alice's Adventures in Wonderland Chapter 1-0001.jpg" would
        #give the following extracted name: "Alice's Adventures in Wonderland Chapter 1")

        if front_JPEG_file_names not in [None, []]:
            OCR_text_file_name = re.findall(r"(.+?)[- _]*[\d]*.jpg$", front_JPEG_file_names[0])[0]

        #The list "back_JPEG_file_names" is populated with the ".jpg" file names in
        #the "scans_folder_name" folder.
        back_JPEG_file_names = ([file_name for file_name in sorted(os.listdir(os.path.join(cwd,
        scans_folder_name)), key=return_file_name_suffix_integer) if (file_name[:4].lower()=="back" and file_name[-4:] == ".jpg")])

        if front_JPEG_file_names in [None, []] and back_JPEG_file_names in [None, []]:
            print(missing_scans_string)
            input(press_any_key_string)
            sys.exit(1)
        elif not OCR_text_file_name and back_JPEG_file_names not in [None, []]:
            OCR_text_file_name = re.findall(r"(.+?)[- _]*[\d]*.jpg$", back_JPEG_file_names[0])[0]
            
            #If the file name is prefixed with "back", then the prefix will 
            #be sliced off to get the actual file name, including any separator 
            #such as a space, hyphen, underscore or "+" sign that act as file name 
            #separators.           
            if len(OCR_text_file_name) >= 6 and OCR_text_file_name[:5].lower() in ["back ", "back-", "back_", "back+"]:
                OCR_text_file_name = OCR_text_file_name[5:].strip()
            elif len(OCR_text_file_name) >= 5 and OCR_text_file_name[:4].lower() == "back":
                OCR_text_file_name = OCR_text_file_name[4:].strip()
        #If there are right-hand pages ("front_JPEG_file_names not in [None, []]")
        #and there are left-hand pages ("back_JPEG_file_names not in [None, []]") and 
        #there are more right-hand pages than left-hand pages, then the code will start 
        #collating the pages from the first right-hand page, alternating between right-hand 
        #and left-hand pages. A "try/except" statement is included in when dealing with 
        #the left-hand pages, in case there are no more of these.
        if (front_JPEG_file_names not in [None, []] and back_JPEG_file_names not in [None, []] and
        len(front_JPEG_file_names) >= len(back_JPEG_file_names)):
            #The counter "back_page_index", initialized to -1 for 
            #the last index of "back_JPEG_file_names", will be 
            #decremented with each iteration of the "for" loop,
            #as the stack of pages was flipped when scanning the 
            #"back" pages, so the flip side of the first page is 
            #actually at the bottom of the stack of "back" pages.
            back_page_index = -1
            for i in range(len(front_JPEG_file_names)):
                JPEG_file_names.append(front_JPEG_file_names[i])
                try:
                    JPEG_file_names.append(back_JPEG_file_names[back_page_index])
                    back_page_index -= 1
                except IndexError:
                    pass
        #If there are right-hand pages ("front_JPEG_file_names not in [None, []]")
        #and there are left-hand pages ("back_JPEG_file_names not in [None, []]") and 
        #there are less right-hand pages than left-hand pages, then the code will start 
        #collating the pages from the first right-hand page, alternating between right-hand 
        #and left-hand pages. A "try/except" statement is included in when dealing with 
        #the right-hand pages, in case there are no more of these.
        elif (front_JPEG_file_names not in [None, []] and back_JPEG_file_names not in [None, []] and
        len(front_JPEG_file_names) < len(back_JPEG_file_names)):
            for i in range(len(back_JPEG_file_names)):
                try:
                    JPEG_file_names.append(front_JPEG_file_names[i])
                except IndexError:
                    pass
                JPEG_file_names.append(back_JPEG_file_names[back_page_index])
                back_page_index -= 1
        #If there are only right-facing pages, then these will be appended in order 
        #to the list "JPEG_file_names"
        elif front_JPEG_file_names not in [None, []] and back_JPEG_file_names in [None, []]:
            for i in range(len(front_JPEG_file_names)):
                JPEG_file_names.append(front_JPEG_file_names[i])
        #As only back side pages will be scanned, we can proceed in increasing page order.
        elif front_JPEG_file_names in [None, []] and back_JPEG_file_names not in [None, []]:
            for i in range(len(back_JPEG_file_names)):
                JPEG_file_names.append(back_JPEG_file_names[i])
    #If the JPEG files were scanned in duplex mode, then all of the pages (front and back)
    #were numbered successively, so no interleaving is requred and the file names are simply 
    #sorted in ascending order using the key provided by the function "return_file_name_suffix_integer()"
    else: 
        #The list "JPEG_file_names" is populated with the ".jpg" file names in
        #the "Training&Validation Data" folder.The list is sorted in ascending order 
        #using the key provided by the function "return_file_name_suffix_integer()",
        #which returns the integer-casted value of the sequence of one or more digits 
        #preceding the ".jpg" file extension, or zero if there are no such sequences
        #in the file name. This will allow the "sorted()" method to sort padded 
        #(e.g., "my_file-0001.jpg") or non-padded (e.g., "my_file-1") file names,
        #provided that the numbering pattern is uniform throughout the files.
        #This will prevent "my_file-10.jpg" from appearing before "my_file-2.jpg"
        #in the sorted list.
        JPEG_file_names = ([file_name for file_name in sorted(os.listdir(os.path.join(cwd,
        scans_folder_name)), key=return_file_name_suffix_integer) if file_name[-4:] == ".jpg"])
        if JPEG_file_names in [None, []]:
            print(missing_scans_string)
            input(press_any_key_string)
            sys.exit(1)
        else:
            OCR_text_file_name = re.findall(r"(.+?)[- _]*[\d]*.jpg$", JPEG_file_names[0])[0]
    
    if JPEG_file_names == []:
        print(missing_scans_string)
        input(press_any_key_string)
        sys.exit(1)
    #=======================================================================================================

    #If either the "Blank Braille Cell Grid Scan" subfolder within the "Scans" subfolder is missing, or 
    #if it doesn't contain any JPEG scans, then the folder will be created if needed and the code will 
    #exit the application while printing the "missing_blank_braille_sheet_scan_string" on-screen.
    missing_blank_braille_sheet_scan_string = "\n" + textwrap.fill(f"Please add a single JPEG scan of your blank Braille sheet (an odd-numbered notebook page, with the gutter margin on the left-hand side and nothing written in it) in the '{blank_grid_folder_name}' subfolder of the '{scans_folder_name}' subfolder of the BrailleReader folder and launch the application again.", width=columns) + "\n"     

    if not os.path.exists(blank_grid_folder_path):
        os.makedirs(blank_grid_folder_path) 
        print(missing_blank_braille_sheet_scan_string)
        input(press_any_key_string)
        sys.exit(1)

    #The list "blank_grid_JPEG_file_names" is populated with the ".jpg" file names in
    #the "Blank Braille Cell Grid Scan" subfolder of the "Scans" subfolder. The list 
    #is sorted in ascending order using the key provided by the function "return_file_name_suffix_integer()",
    #which returns the integer-casted value of the sequence of one or more digits 
    #preceding the ".jpg" file extension, or zero if there are no such sequences
    #in the file name. This will allow the "sorted()" method to sort padded 
    #(e.g., "my_file-0001.jpg") or non-padded (e.g., "my_file-1") file names,
    #provided that the numbering pattern is uniform throughout the files.
    #This will prevent "my_file-10.jpg" from appearing before "my_file-2.jpg"
    #in the sorted list.
    blank_grid_JPEG_file_names = ([file_name for file_name in sorted(os.listdir(blank_grid_folder_path), 
        key=return_file_name_suffix_integer) if file_name[-4:] == ".jpg"])

    if len(blank_grid_JPEG_file_names) != 1:
        print(missing_blank_braille_sheet_scan_string)
        input(press_any_key_string)
        sys.exit(1) 
    
    #The "get_black_square_measurements_in_template()" function will calculate various 
    #coordinates and distances pertaining to the black squares in the template at 
    #300 dpi and return them.
    (top_y_black_squares_in_template,
    bottom_y_black_squares_in_template,
    grid_top_y_in_template,
    horizontal_pixel_distance_between_center_of_the_black_squares_template,
    black_squares_center_y_template,
    vertical_pixel_distance_between_center_of_the_black_squares_and_top_of_grid_template
    ) = get_black_square_measurements_in_template(template_pixel_width_at_300_dpi)
        
    #The image is loaded using the "cv2.imread" method.
    blank_grid_scan_image = cv2.imread(os.path.join(blank_grid_folder_path, blank_grid_JPEG_file_names[0]), flags=cv2.IMREAD_GRAYSCALE) 
    
    #The function "find_squares_and_segment_scan()" will first find the
    #coordinates of the black squares by calling the "find_black_squares()"
    #function. The canvas will be rotated if a tilt was detected, and then 
    #the slicing area in each square cell of the Braille cell grid will be appended 
    #to the "list_of_x_y_cell_segmentation_coordinates" list in the "segment_scan()"
    #function. Finally, the segmentation results will be drawn onto a copy of the scans 
    #to convey the results to the user.
    list_of_x_y_cell_segmentation_coordinates, scan_image = find_squares_and_segment_scan(
        blank_grid_scan_image,
        blank_grid_JPEG_file_names[0],
        blank_grid_folder_path,
        excluded_border_pixels, 
        bottom_y_coordinate_for_scanning_for_black_squares,
        template_pixel_width_at_300_dpi,
        scan_dpi_correction_factor,
        horizontal_pixel_distance_between_center_of_the_black_squares_template,
        vertical_pixel_distance_between_center_of_the_black_squares_and_top_of_grid_template,
        brightness_level,
        contrast_level,
        paper_color_filter_threshold,
        is_A4_format_selected,
        page_numbers_font)
    
    #The function "get_braille_subcell_average_grayscale_values()" will cycle through every
    #Braille cell of every nested list in "list_of_x_y_cell_segmentation_coordinates" representing 
    #the different rows on the notebook page scan and split it further into six square subcells 
    #where the dots may be present. It will then calculate the average grayscale value for each 
    #subcell within a Braille cell and return a nested list of the results in the following 
    #format: [[[row_1_braille_cell_1_subcell_1, row_1_braille_cell_1_subcell_2, row_1_braille_cell_1_subcell_3, 
    #       row_1_braille_cell_1_subcell_4, row_1_braille_cell_1_subcell_5, row_1_braille_cell_1_subcell_6], 
    #
    #       [row_1_braille_cell_2_subcell_1, row_1_braille_cell_2_subcell_2, row_1_braille_cell_2_subcell_3, 
    #       row_1_braille_cell_2_subcell_4, row_1_braille_cell_2_subcell_5, row_1_braille_cell_2_subcell_6],

    #       etc.. ]]
    list_of_braille_subcell_average_grayscale_values = get_braille_subcell_average_grayscale_values(scan_image, list_of_x_y_cell_segmentation_coordinates)
    
    #The "flattened_list_of_subcell_average_grayscale_values" list contains the 
    #list of all subcell grayscale values, for all Braille cell of every row.
    #It will be used to calculate the average empty subcell grayscale value. 
    flattened_list_of_subcell_average_grayscale_values = [
        subcell_grayscale_value for row in list_of_braille_subcell_average_grayscale_values 
        for braille_cell in row for subcell_grayscale_value in braille_cell
        ] 
    
    #The function "get_list_average_and_standard_deviation()" will return 
    #the average and standard deviation for a list of numbers.
    average_blank_subcell_grayscale_value, standard_deviation_blank_subcell_grayscale_values = (
        get_list_average_and_standard_deviation(flattened_list_of_subcell_average_grayscale_values))
    
    #The grayscale threshold below which Braille dots are detected is calculated 
    #by subtracting 'Braille Dot Detection Multiplier' times the standard deviation
    #from the mean.
    grayscale_threshold_below_which_dots_are_detected = average_blank_subcell_grayscale_value - number_of_standard_deviations_for_detecting_dots * standard_deviation_blank_subcell_grayscale_values
    
    len_JPEG_file_names = len(JPEG_file_names)
    
    #The function "get_terminal_dimensions()" will return the number of columns 
    #and rows in the console, to allow to properly format the text and dividers.
    columns, lines = get_terminal_dimensions()
    
    print("\n" + "=" * columns)
    print(textwrap.fill("Distribution of the Braille empty subcell grayscale values of the blank notebook scan:", width = columns))
    print("=" * columns)
    print(textwrap.fill(f"- Average: {round(average_blank_subcell_grayscale_value, 2)}", width = columns))
    print(textwrap.fill(f"- Standard Deviation: {round(standard_deviation_blank_subcell_grayscale_values, 2)}", width = columns))
    print(textwrap.fill(f"- Provided that it is a normal distribution spanning 3 standard deviations on either side of the mean, the grayscale values for the blank notebook pages should span from: {round(average_blank_subcell_grayscale_value - 3*standard_deviation_blank_subcell_grayscale_values, 2)} to {round(average_blank_subcell_grayscale_value + 3*standard_deviation_blank_subcell_grayscale_values, 2)}", width = columns))
    
    print("\n" + textwrap.fill(f"Therefore, any subcells in the scans of your written pages that have grayscale values darker (lower) than {round(grayscale_threshold_below_which_dots_are_detected, 2)} will be registered as Braille dots (which corresponds to the average minus 'Braille Dot Detection Multiplier' times the standard deviation).", width = columns))
    print("=" * columns)
    
    print("\n\n" + textwrap.fill(f"Currently processing a total of {len_JPEG_file_names} JPEG scan{'s' * (len_JPEG_file_names > 1)}:", width = columns))
    print("")
    
    #The variable "complete_string_of_braille_characters" will store the string of 
    #Braille characters from the OCR step for all JPEG scans found in the "Scans" folder.    
    complete_string_of_braille_characters = ""
    #The list "list_of_braille_subcell_average_grayscale_values_below_threshold"
    #will hold the average grayscale value for all pixels in every subcell that 
    #fell below the threshold for Braille dot detection. It will be used to calculate 
    #the average and standard deviation of the distribution of grayscale values that 
    #met the condition for Braille dot detection, which will help the user in selecting 
    #a value for 'Braille Dot Detection Multiplier'.
    list_of_braille_subcell_average_grayscale_values_below_threshold = []
    
    #Each JPEG scan within the "Scans" folder is submitted to segmentation 
    #and the detected Braille characters will be appended to the string 
    #"complete_string_of_braille_characters". 
    with alive_bar(len_JPEG_file_names) as bar:
        for i in range(len_JPEG_file_names):
            
            #The image is loaded using the "cv2.imread" method.
            braille_jpeg_scan_image = cv2.imread(os.path.join(scans_folder_path, JPEG_file_names[i]), flags=cv2.IMREAD_GRAYSCALE) 
        
            #The function "find_squares_and_segment_scan()" will first find the
            #coordinates of the black squares by calling the "find_black_squares()"
            #function. The canvas will be rotated if a tilt was detected, and then 
            #the slicing area in each square cell of the Braille cell grid will be appended 
            #to the "list_of_x_y_cell_segmentation_coordinates" list in the "segment_scan()"
            #function. Finally, the segmentation results will be drawn onto a copy of the scans 
            #to convey the results to the user.
            list_of_x_y_cell_segmentation_coordinates, scan_image = find_squares_and_segment_scan(
                braille_jpeg_scan_image,
                JPEG_file_names[i],
                scans_folder_path,
                excluded_border_pixels, 
                bottom_y_coordinate_for_scanning_for_black_squares,
                template_pixel_width_at_300_dpi,
                scan_dpi_correction_factor,
                horizontal_pixel_distance_between_center_of_the_black_squares_template,
                vertical_pixel_distance_between_center_of_the_black_squares_and_top_of_grid_template,
                brightness_level,
                contrast_level,
                paper_color_filter_threshold,
                is_A4_format_selected,
                page_numbers_font)
                
            #The function "get_braille_subcell_average_grayscale_values()" will cycle through every
            #Braille cell of every nested list in "list_of_x_y_cell_segmentation_coordinates" representing 
            #the different rows on the notebook page scan and split it further into six square subcells 
            #where the dots may be present. It will then calculate the average grayscale value for each 
            #subcell within a Braille cell and return a nested list of the results in the following 
            #format: [[[row_1_braille_cell_1_subcell_1, row_1_braille_cell_1_subcell_2, row_1_braille_cell_1_subcell_3, 
            #       row_1_braille_cell_1_subcell_4, row_1_braille_cell_1_subcell_5, row_1_braille_cell_1_subcell_6], 
            #
            #       [row_1_braille_cell_2_subcell_1, row_1_braille_cell_2_subcell_2, row_1_braille_cell_2_subcell_3, 
            #       row_1_braille_cell_2_subcell_4, row_1_braille_cell_2_subcell_5, row_1_braille_cell_2_subcell_6],

            #       etc.. ]]
            list_of_braille_subcell_average_grayscale_values = get_braille_subcell_average_grayscale_values(scan_image, list_of_x_y_cell_segmentation_coordinates)

            #Every subcell of every Braille cell of every row will be screened 
            #to see if that subcell's grayscale value falls below the threshold 
            #for Braille dot detection. As the subcell grayscale values were 
            #added in the same order in which Braille dots are labeled (1, 2, 3 
            #in the left column and then 4, 5, and 6 in the right column) then 
            #the Braille character may be designated by a string of Braille 
            #dots corresponding to the subcell index plus one (as the "j" 
            #index is zero-indexed). The "braille_cell_dot_string" string
            #will be used to get the actual Braille character corresponding 
            #to that Braille cell by accessing the dictionary of Braille cell 
            #dot strings  keys to unicode Braille character values 
            #"dictionary_of_braille_cell_dot_string_keys_to_braille_character_values_for_all_64_characters".
            flattened_list_of_braille_character_dot_patterns_in_string_form = []
            for row in list_of_braille_subcell_average_grayscale_values:  
                for braille_cell in row:
                    braille_cell_dot_string = ""
                    for j in range(len(braille_cell)):
                        #If the current subcell's average grayscale value falls below the threshold 
                        #"grayscale_threshold_below_which_dots_are_detected", then a dot is detected 
                        #in that subcell at the dot number "j+1" (as the loop iterator "j" is zero-indexed).
                        if braille_cell[j] < grayscale_threshold_below_which_dots_are_detected:
                            braille_cell_dot_string += str(j+1)
                            #The list "list_of_braille_subcell_average_grayscale_values_below_threshold"
                            #will hold the average grayscale value for all pixels in every subcell that 
                            #fell below the threshold for Braille dot detection. It will be used to calculate 
                            #the average and standard deviation of the distribution of grayscale values that 
                            #met the condition for Braille dot detection, which will help the user in selecting 
                            #a value for 'Braille Dot Detection Multiplier'.
                            list_of_braille_subcell_average_grayscale_values_below_threshold.append(braille_cell[j])
                    #If no dots were detected in this Braille cell, then the value of 
                    #"braille_cell_dot_string" would still be an empty string and 
                    #the empty Braille cell placeholder string will be appended to 
                    #the list instead.
                    if braille_cell_dot_string == "":
                        flattened_list_of_braille_character_dot_patterns_in_string_form.append(empty_braille_cell_placeholder_string)
                    else:
                        flattened_list_of_braille_character_dot_patterns_in_string_form.append(braille_cell_dot_string)
            
            #The variable "complete_string_of_braille_characters" will store the string of 
            #Braille characters from the OCR step for all JPEG scans found in the "Scans" folder.
            for braille_cell_dot_string in flattened_list_of_braille_character_dot_patterns_in_string_form:
                complete_string_of_braille_characters += dictionary_of_braille_cell_dot_string_keys_to_braille_character_values_for_all_64_characters[braille_cell_dot_string]
                
            bar()
    
    #The list "list_of_braille_subcell_average_grayscale_values_below_threshold"
    #will hold the average grayscale value for all pixels in every subcell that 
    #fell below the threshold for Braille dot detection. It will be used to calculate 
    #the average and standard deviation of the distribution of grayscale values that 
    #met the condition for Braille dot detection, which will help the user in selecting 
    #a value for 'Braille Dot Detection Multiplier'.
    
    #The function "get_list_average_and_standard_deviation()" will return 
    #the average and standard deviation for a list of numbers.
    (average_braille_subcell_grayscale_value_below_threshold, 
    standard_deviation_braille_subcell_grayscale_value_below_threshold) = (
        get_list_average_and_standard_deviation(list_of_braille_subcell_average_grayscale_values_below_threshold))
    
    #The function "get_terminal_dimensions()" will return the number of columns 
    #and rows in the console, to allow to properly format the text and dividers.
    columns, lines = get_terminal_dimensions()
    
    print("\n" + "=" * columns)
    print(textwrap.fill("Distribution of the grayscale values of the Braille subcells in which a Braille dot was detected:", width = columns))
    print("=" * columns)
    print(textwrap.fill(f"- Average: {round(average_braille_subcell_grayscale_value_below_threshold, 2)}", width = columns))
    print(textwrap.fill(f"- Standard Deviation: {round(standard_deviation_braille_subcell_grayscale_value_below_threshold, 2)}", width = columns))
    
    #The darkest grayscale value of the distribution of grayscale values for the subcells in which 
    #a Braille dot was detected is calculated by subtracting three standard deviations from the 
    #average of that distribution.
    darkest_grayscale_value = round(average_braille_subcell_grayscale_value_below_threshold - 3*standard_deviation_braille_subcell_grayscale_value_below_threshold, 2)
    #The lightest grayscale value of the distribution of grayscale values for the subcells in which 
    #a Braille dot was detected is calculated by adding three standard deviations from the 
    #average of that distribution.
    lightest_grayscale_value = round(average_braille_subcell_grayscale_value_below_threshold + 3*standard_deviation_braille_subcell_grayscale_value_below_threshold, 2)
    
    print(textwrap.fill(f"- Provided that it is a normal distribution spanning 3 standard deviations on either side of the mean, the grayscale values for detected Braille dot subcells should span from: {darkest_grayscale_value} to {lightest_grayscale_value}", width = columns))
    
    print("\n" + textwrap.fill(f"Therefore, the lightest (highest) grayscale value of the subcells that fell below the threshold would correspond to a 'Braille Dot Detection Multiplier' setting of {round((average_blank_subcell_grayscale_value - lightest_grayscale_value)/standard_deviation_blank_subcell_grayscale_values, 2)} blank notebook page standard deviations (current setting: {number_of_standard_deviations_for_detecting_dots}).", width = columns))
    print("=" * columns)
    
    print("\n\n" + textwrap.fill(f"Done processing the scan data, now transcribing the Braille into print form.", width = columns))
    
    #=========================================================================================================
    #LOADING LANGUAGE JSON DICTIONARY AND RTF PROLOG STRING
    #=========================================================================================================
    #The function "get_braille_json_data()" will create a Braille JSON
    #file corresponding to the current Braille mode if it is absent from 
    #the root folder, and open it to retrieve the Braille JSON dictionary 
    #and language string that is the key to the nested JSON dictionary 
    #containing the formatting and Braille character list data.
    braille_json_dictionary, language_string_lowercased = get_braille_json_data(current_braille_mode)
    
    with open(rtf_prolog_file_name, "r", encoding="utf-8") as f:
        rtf_prolog_text = f.read()
    
    #=========================================================================================================
    #TRANSCRIBING BRAILLE CHARACTERS
    #=========================================================================================================
    #The nested dictionary within the "braille_json_dictionary" is stored 
    #in the "braille_json_dictionary_nested_dictionary" variable.
    braille_json_dictionary_nested_dictionary = list(braille_json_dictionary.values())[0]
    
    #When checking for duplicate Braille character labels, the formatting elements such 
    #as the opening and closing bold typeform indicators also need to be included, which 
    #are stored in the list "braille_formatting_elements_list".
    braille_formatting_elements_list = []
    
    #If the current key "key_string" is absent from the Braille JSON dictionary,
    #then the code will exit the application while printing the "missing_key_string" 
    #on-screen, otherwise its value will be returned.
    typos_braille_designator, braille_formatting_elements_list = get_value_from_braille_json_dictionary_nested_dictionary(braille_json_dictionary_nested_dictionary, "Typos Braille Designator", braille_formatting_elements_list, current_braille_mode)
    uppercase_prefix_braille_character, braille_formatting_elements_list = get_value_from_braille_json_dictionary_nested_dictionary(braille_json_dictionary_nested_dictionary, "Uppercase Prefix", braille_formatting_elements_list, current_braille_mode)
    decimal_point_braille_character_list, braille_formatting_elements_list = get_value_from_braille_json_dictionary_nested_dictionary(braille_json_dictionary_nested_dictionary, "Decimal Point Character", braille_formatting_elements_list, current_braille_mode)    
    numeric_fraction_line_braille_character_list, braille_formatting_elements_list = get_value_from_braille_json_dictionary_nested_dictionary(braille_json_dictionary_nested_dictionary, "Numeric Fraction Line", braille_formatting_elements_list, current_braille_mode)
    #A different subset of Braille JSON keys is used when in coding Braille mode.
    if current_braille_mode == coding_braille_mode_string:
        #If the current key "key_string" is absent from the Braille JSON dictionary,
        #then the code will exit the application while printing the "missing_key_string" 
        #on-screen, otherwise its value will be returned.
        ocr_output_file_format, braille_formatting_elements_list = get_value_from_braille_json_dictionary_nested_dictionary(braille_json_dictionary_nested_dictionary, "Code File Extension", braille_formatting_elements_list, current_braille_mode)
        new_line_braille_character, braille_formatting_elements_list = get_value_from_braille_json_dictionary_nested_dictionary(braille_json_dictionary_nested_dictionary, "New Line Braille Character", braille_formatting_elements_list, current_braille_mode)
        tab_braille_character, braille_formatting_elements_list = get_value_from_braille_json_dictionary_nested_dictionary(braille_json_dictionary_nested_dictionary, "Tab Braille Character", braille_formatting_elements_list, current_braille_mode)
        number_of_spaces_for_tabs, braille_formatting_elements_list = get_value_from_braille_json_dictionary_nested_dictionary(braille_json_dictionary_nested_dictionary, "Number of Spaces for Tabs", braille_formatting_elements_list, current_braille_mode)
        
        #If the value of "number_of_spaces_for_tabs" is invalid, or lesser than one, 
        #then the default value of 4 will be used instead. 
        if not is_valid_positive_non_zero_int_or_float(number_of_spaces_for_tabs):
            #The default number of spaces that Braille tab characters 
            #will be replaced by in the coding Braille mode is set to 4.
            number_of_spaces_for_tabs = default_number_of_spaces_for_tabs
        #Otherwise its value will be casted to an integer in case it was a float value.
        else:
            number_of_spaces_for_tabs = round(number_of_spaces_for_tabs)
    #This "else" statement will extract the Braille typeform indicators
    #and RTF commands from the JSON files when in Grade I Braille Mode 
    #or Extended Grade I Braille Mode.
    else:
        #If the current key "key_string" is absent from the Braille JSON dictionary,
        #then the code will exit the application while printing the "missing_key_string" 
        #on-screen, otherwise its value will be returned.
        
        #When checking for duplicate Braille character labels, the formatting elements such 
        #as the opening and closing bold typeform indicators also need to be included, which 
        #are stored in the list "braille_formatting_elements_list".
        thousandths_separator_braille_character_list, braille_formatting_elements_list = get_value_from_braille_json_dictionary_nested_dictionary(braille_json_dictionary_nested_dictionary, "Thousandths Separator Character", braille_formatting_elements_list, current_braille_mode)
        italics_opening_rtf_command_in_braille, braille_formatting_elements_list = get_value_from_braille_json_dictionary_nested_dictionary(braille_json_dictionary_nested_dictionary, "Italics Opening RTF Command in Braille", braille_formatting_elements_list,current_braille_mode)
        italics_closing_rtf_command_in_braille, braille_formatting_elements_list = get_value_from_braille_json_dictionary_nested_dictionary(braille_json_dictionary_nested_dictionary, "Italics Closing RTF Command in Braille", braille_formatting_elements_list, current_braille_mode)
        caps_opening_rtf_command_in_braille, braille_formatting_elements_list = get_value_from_braille_json_dictionary_nested_dictionary(braille_json_dictionary_nested_dictionary, "Caps Opening RTF Command in Braille", braille_formatting_elements_list, current_braille_mode)
        caps_closing_rtf_command_in_braille, braille_formatting_elements_list = get_value_from_braille_json_dictionary_nested_dictionary(braille_json_dictionary_nested_dictionary, "Caps Closing RTF Command in Braille", braille_formatting_elements_list, current_braille_mode)
        bold_opening_rtf_command_in_braille, braille_formatting_elements_list = get_value_from_braille_json_dictionary_nested_dictionary(braille_json_dictionary_nested_dictionary, "Bold Opening RTF Command in Braille", braille_formatting_elements_list, current_braille_mode)
        bold_closing_rtf_command_in_braille, braille_formatting_elements_list = get_value_from_braille_json_dictionary_nested_dictionary(braille_json_dictionary_nested_dictionary, "Bold Closing RTF Command in Braille", braille_formatting_elements_list, current_braille_mode)
        underline_opening_rtf_command_in_braille, braille_formatting_elements_list = get_value_from_braille_json_dictionary_nested_dictionary(braille_json_dictionary_nested_dictionary, "Underline Opening RTF Command in Braille", braille_formatting_elements_list, current_braille_mode)
        underline_closing_rtf_command_in_braille, braille_formatting_elements_list = get_value_from_braille_json_dictionary_nested_dictionary(braille_json_dictionary_nested_dictionary, "Underline Closing RTF Command in Braille", braille_formatting_elements_list, current_braille_mode)
        smallcaps_opening_rtf_command_in_braille, braille_formatting_elements_list = get_value_from_braille_json_dictionary_nested_dictionary(braille_json_dictionary_nested_dictionary, "Smallcaps Opening RTF Command in Braille", braille_formatting_elements_list, current_braille_mode)
        smallcaps_closing_rtf_command_in_braille, braille_formatting_elements_list = get_value_from_braille_json_dictionary_nested_dictionary(braille_json_dictionary_nested_dictionary, "Smallcaps Closing RTF Command in Braille", braille_formatting_elements_list, current_braille_mode)
        line_break_rtf_command_in_braille, braille_formatting_elements_list = get_value_from_braille_json_dictionary_nested_dictionary(braille_json_dictionary_nested_dictionary, "Line Break RTF Command in Braille", braille_formatting_elements_list, current_braille_mode)
        paragraph_break_rtf_command_in_braille, braille_formatting_elements_list = get_value_from_braille_json_dictionary_nested_dictionary(braille_json_dictionary_nested_dictionary, "Paragraph Break RTF Command in Braille", braille_formatting_elements_list, current_braille_mode)
        page_break_rtf_command_in_braille, braille_formatting_elements_list = get_value_from_braille_json_dictionary_nested_dictionary(braille_json_dictionary_nested_dictionary, "Page Break RTF Command in Braille", braille_formatting_elements_list, current_braille_mode)
        section_break_rtf_command_in_braille, braille_formatting_elements_list = get_value_from_braille_json_dictionary_nested_dictionary(braille_json_dictionary_nested_dictionary, "Section Break RTF Command in Braille", braille_formatting_elements_list, current_braille_mode)
        subscript_rtf_command_in_braille, braille_formatting_elements_list = get_value_from_braille_json_dictionary_nested_dictionary(braille_json_dictionary_nested_dictionary, "Subscript RTF Command in Braille", braille_formatting_elements_list, current_braille_mode)
        superscript_rtf_command_in_braille, braille_formatting_elements_list = get_value_from_braille_json_dictionary_nested_dictionary(braille_json_dictionary_nested_dictionary, "Superscript RTF Command in Braille", braille_formatting_elements_list, current_braille_mode)
        tab_rtf_command_in_braille, braille_formatting_elements_list = get_value_from_braille_json_dictionary_nested_dictionary(braille_json_dictionary_nested_dictionary, "Tab RTF Command in Braille", braille_formatting_elements_list, current_braille_mode)
        left_alignment_rtf_command_in_braille, braille_formatting_elements_list = get_value_from_braille_json_dictionary_nested_dictionary(braille_json_dictionary_nested_dictionary, "Left Alignment RTF Command in Braille", braille_formatting_elements_list, current_braille_mode)
        right_alignement_rtf_command_in_braille, braille_formatting_elements_list = get_value_from_braille_json_dictionary_nested_dictionary(braille_json_dictionary_nested_dictionary, "Right Alignment RTF Command in Braille", braille_formatting_elements_list, current_braille_mode)
        centered_alignment_rtf_command_in_braille, braille_formatting_elements_list = get_value_from_braille_json_dictionary_nested_dictionary(braille_json_dictionary_nested_dictionary, "Centered Alignment RTF Command in Braille", braille_formatting_elements_list, current_braille_mode)
        justified_alignment_rtf_command_in_braille, braille_formatting_elements_list = get_value_from_braille_json_dictionary_nested_dictionary(braille_json_dictionary_nested_dictionary, "Justified Alignment RTF Command in Braille", braille_formatting_elements_list, current_braille_mode)
        do_not_split_this_paragraph_rtf_command_in_braille, braille_formatting_elements_list = get_value_from_braille_json_dictionary_nested_dictionary(braille_json_dictionary_nested_dictionary, "Do Not Split This Paragraph RTF Command in Braille", braille_formatting_elements_list, current_braille_mode)
    
    #The function "check_braille_formatting_elements_list_for_ambiguities()" will check if 
    #some values within "braille_formatting_elements_list" are found within other elements 
    #in this list, which could lead to to substitutions within RTF commands. It will provide 
    #all of the pairs of ambiguous formatting elements to the user so that they could fix 
    #the Braille JSON file.
    check_braille_formatting_elements_list_for_ambiguities(braille_formatting_elements_list, current_braille_mode)
    
    #The Braille character list is extracted from the nested JSON dictionary
    #and then sorted in decreasing order of the Braille string length. This way,
    #longer sequences of Braille characters will be processed before shorter ones,
    #thus avoiding issues such as ["⠶", r"'"] being processed before ["⠶⠶", '"'].
    braille_character_list = braille_json_dictionary_nested_dictionary["Character List"]
    braille_character_list.sort(key=lambda x:len(x[0]), reverse = True)
    
    #When checking for duplicate Braille character labels, the formatting elements such 
    #as the opening and closing bold typeform indicators also need to be included, which 
    #are stored in the list "braille_formatting_elements_list".
    braille_character_list_including_formatting_elements = [element[0] for element in braille_character_list] + braille_formatting_elements_list
    
    #The set of duplicate character labels is obtained by casting the list 
    #from the list comprehension that checks every element of 
    #"braille_character_list_including_formatting_elements" for 
    #elements of which the count exceeds one to a set.
    duplicate_braille_character_labels = set([element for element in braille_character_list_including_formatting_elements if braille_character_list_including_formatting_elements.count(element) > 1])
    
    if duplicate_braille_character_labels:
        #The function "get_terminal_dimensions()" will return the number of columns 
        #and rows in the console, to allow to properly format the text and dividers.
        columns, lines = get_terminal_dimensions()

        duplicate_braille_character_labels_string = "\n" + textwrap.fill(f"The following Braille character labels are present in duplicate in the '{current_braille_mode + ".json"}' JSON file. Please correct these ambiguities in the JSON file and launch the application again.", width=columns) + "\n"
        print(duplicate_braille_character_labels_string)

        for duplicate_braille_character_label in duplicate_braille_character_labels:
            print(f"'{duplicate_braille_character_label}'")
    
        input(press_any_key_string)
        sys.exit(1) 
    
    #A placeholder string "P" is added at the beginning and end of the 
    #"complete_transcribed_string" because the code needs to slice the 
    #remaining string after typeform indicators. The placeholders will 
    #be removed after calling the "transcribe_grade_I_braille()" or 
    #transcribe_grade_I_braille_coding_mode()" functions.
    placeholder_string = "P"
    complete_string_of_braille_characters = placeholder_string + complete_string_of_braille_characters + placeholder_string
    
    #The typos designated by the Braille characters "typos_braille_designator" 
    #are replaced with empty strings to remove them.
    complete_string_of_braille_characters = re.sub(typos_braille_designator, "", complete_string_of_braille_characters)
    
    #A different function is called is used when in coding Braille mode,
    #as there is no need to deal with typeform indicators with code files.
    if current_braille_mode == coding_braille_mode_string:
        complete_transcribed_string = transcribe_grade_I_braille_coding_mode(
            uppercase_prefix_braille_character,
            decimal_point_braille_character_list,
            numeric_fraction_line_braille_character_list,
            new_line_braille_character, 
            tab_braille_character,
            number_of_spaces_for_tabs,
            braille_character_list,
            complete_string_of_braille_characters,
            current_braille_mode
        )
    #This "else" statement will run when the Grade I Braille Mode 
    #or the Extended Grade I Braille Mode are selected.
    else:
        #The "transcribe_grade_I_braille()" function will transcribe the 
        #Braille characters into printed form and return the corresponding 
        #string.
        complete_transcribed_string = transcribe_grade_I_braille(
            uppercase_prefix_braille_character,
            decimal_point_braille_character_list,
            thousandths_separator_braille_character_list,
            numeric_fraction_line_braille_character_list,
            braille_character_list,
            complete_string_of_braille_characters,
            language_string_lowercased,
            ocr_output_file_format,
            rtf_prolog_text,
            italics_opening_rtf_command_in_braille,
            italics_closing_rtf_command_in_braille,
            caps_opening_rtf_command_in_braille,
            caps_closing_rtf_command_in_braille,
            bold_opening_rtf_command_in_braille,
            bold_closing_rtf_command_in_braille,
            underline_opening_rtf_command_in_braille,
            underline_closing_rtf_command_in_braille,
            smallcaps_opening_rtf_command_in_braille,
            smallcaps_closing_rtf_command_in_braille,
            line_break_rtf_command_in_braille,
            paragraph_break_rtf_command_in_braille,
            page_break_rtf_command_in_braille,
            section_break_rtf_command_in_braille,
            subscript_rtf_command_in_braille,
            superscript_rtf_command_in_braille,
            tab_rtf_command_in_braille,
            left_alignment_rtf_command_in_braille,
            right_alignement_rtf_command_in_braille,
            centered_alignment_rtf_command_in_braille,
            justified_alignment_rtf_command_in_braille,
            do_not_split_this_paragraph_rtf_command_in_braille,
            current_braille_mode
        )  
    
    #A placeholder string "P" is added at the beginning and end of the 
    #"complete_transcribed_string" because the code needs to slice the 
    #remaining string after typeform indicators. The placeholders will 
    #be removed after calling the "transcribe_grade_I_braille()" or 
    #transcribe_grade_I_braille_coding_mode()" functions.
    complete_transcribed_string = complete_transcribed_string[1:-1]

    #Spaces (if present) are then removed before closing parentheses,
    #question marks, exclamation marks, commas, colons, semicolons and RTF escapes
    #for closing double (\'94) or single (\'92) quotes, as there should typically
    #not be any spaces before these characters in English text.    
    if language_string_lowercased == "english" and current_braille_mode != coding_braille_mode_string:
        (complete_transcribed_string.replace(" .", ".").replace(" ,", ",").replace(" :", ":")
        .replace(" ;", ";").replace("( ", "(").replace(" )", ")").replace(" ?", "?")
        .replace(" !", "!").replace("\\'93 ", "\\'93").replace("\\'91 ", "\\'91")
        .replace(" \\'94", "\\'94").replace(" \\'92", "\\'92"))
 
    #The value of "ocr_output_file_format" is lowercased for use as a file extension, 
    #any periods are removed, as a period will be added when writing the document file
    #and any residual spaces are stripped out.    
    ocr_output_file_format = ocr_output_file_format.lower().replace(".", "").strip()
    
    if ocr_output_file_format == "rtf":
        #The RTF escapes are substituted for the symbols to allow for adequate representation within
        #the RTF file.
        rtf_escapes = [['…', r"\'85"], ['†', r"\'86"], ['‡', r"\'87"],  ['✕', r"\'d7"], ['×', r"\'d7"], 
        [r"\+", r"\'2b"], ['⋅', r"\'b7"], ['·', r"\'b7"], ['÷', r"\'f7"], ['/', r"\'2f"], ['>', r"\'3e"], 
        ['<', r"\'3c"], ['¢', r"\'a2"], [r"\$", r"\'24"], ['¤', r"\'A4"], ['¥', r"\'a5"],  [r'\[', r"\'5b"],
        [r"\]", r"\'5d"], [r"\^", r"\'5e"], ['‸', r"\'5e"], ['ˆ', r"\'88"], ['`', r"\'60"], ['´', r"\'b4"], 
        ['”', r"\'94"], [r"\|", r"\'7c"], ['¦', r"\'a6"], ['£', r"\'a3"], ['″', r"\'22"], ['%', r"\'25"], 
        ['‰', r"\'89"], ['Š', r"\'8a"], ['š', r"\'9a"], ['‹', r"\'8b"], ['›', r"\'9b"], ['Œ', r"\'8c"], 
        ['œ', r"\'9c"], ['Ÿ', r"\'9f"], ['Ž', r"\'8e"], ['ž', r"\'9e"], ['°', r"\'b0"], ['#', r"\'23"], 
        ['&', r"\'26"], ['©', r"\'a9"], ['™', r"\'99"], ['•', r"\'95"], ['@', r"\'40"], [r'\*', r"\'2a"], 
        ['~', r"\'98"], ['∼', r"\'98"], ['±', r"\'b1"], ['€', r"\'80"], ['ƒ', r"\'83"], ['‚', r"\'82"], 
        ['„', r"\'84"], ['¶', r"\'b6"], ['®', r"\'ae"], ['§', r"\'a7"], ['«', r"\'ab"], ['»', r"\'bb"], 
        ['¡', r"\'a1"], ['¿', r"\'bf"], ['¨', r"\'a8"], ['ª', r"\'aa"], ['º', r"\'ba"], ['¬', r"\'ac"], 
        ['¯', r"\'af"], ['ˉ', r"\'af"], ['¼', r"\'bc"], ['½', r"\'bd"], ['¾', r"\'be"], ['¹', r"\'b9"], 
        ['²', r"\'b2"], ['³', r"\'b3"], ['µ', r"\'b5"], ['¸', r"\'b8"], ['À', r"\'c0"], ['Á', r"\'c1"], 
        ['Â', r"\'c2"], ['Ã', r"\'c3"], ['Ä', r"\'c4"], ['Å', r"\'c5"], ['Æ', r"\'c6"], ['Ç', r"\'c7"], 
        ['È', r"\'c8"], ['É', r"\'c9"], ['Ê', r"\'ca"], ['Ë', r"\'cb"], ['Ì', r"\'cc"], ['Í', r"\'cd"], 
        ['Î', r"\'ce"], ['Ï', r"\'cf"], ['Ð', r"\'d0"], ['Ñ', r"\'d1"], ['Ò', r"\'d2"], ['Ó', r"\'d3"], 
        ['Ô', r"\'d4"], ['Õ', r"\'d5"], ['Ö', r"\'d6"], ['Ø', r"\'d8"], ['Ù', r"\'d9"], ['Ú', r"\'da"], 
        ['Û', r"\'db"], ['Ü', r"\'dc"], ['Ý', r"\'dd"], ['Þ', r"\'de"], ['ß', r"\'df"], ['à', r"\'e0"], 
        ['á', r"\'e1"], ['â', r"\'e2"], ['ã', r"\'e3"], ['ä', r"\'e4"], ['å', r"\'e5"], ['æ', r"\'e6"], 
        ['ç', r"\'e7"], ['è', r"\'e8"], ['é', r"\'e9"], ['ê', r"\'ea"], ['ë', r"\'eb"], ['ì', r"\'ec"], 
        ['í', r"\'ed"], ['î', r"\'ee"], ['ï', r"\'ef"], ['ð', r"\'f0"], ['ñ', r"\'f1"], ['ò', r"\'f2"], 
        ['ó', r"\'f3"], ['ô', r"\'f4"], ['õ', r"\'f5"], ['ö', r"\'f6"], ['ø', r"\'f8"], ['ù', r"\'f9"], 
        ['ú', r"\'fa"], ['û', r"\'fb"], ['ü', r"\'fc"], ['ý', r"\'fd"], ['þ', r"\'fe"], ['ÿ', r"\'ff"], 
        [r"\-", r"\'2d"], ["—", r"\'97"], ['–', r"\'96"], ['_', r"\'5f"], ["‘", r"\'91"], ["’", r"\'92"], 
        ['“', r"\'93"], ['=', r"\'3d"]]
        for escape in rtf_escapes:
            complete_transcribed_string = re.sub(escape[0], escape[1], complete_transcribed_string)
        #If the output file format is RTF, then the "complete_transcribed_string" is 
        #prefaced with the prolog string and suffixed with a closing curly bracket. 
        complete_transcribed_string = rtf_prolog_text + complete_transcribed_string + "}"

    #These changes apply to the TXT files, which may have RTF commands in them,
    #and must not be made when the coding mode is enabled, as there shouldn't be 
    #any RTF commands in there, and we do not want to remove spaces that were 
    #substituted for "\tab" RTF commands in code files.
    if current_braille_mode != coding_braille_mode_string:
        #Perform a series of string substitutions on "complete_transcribed_string"
        #to yield the final text. The following line replaces replaces "\par" with "\par\pard ",
        #to set the new paragraph's formatting to the default settings. 
        #An extra space is included after every RTF command, in case the user forgot to include
        #the optional space after RTF commands, which would "eat up" a regular space. Any spaces
        #in excess of two are automatically filtered out right after.
        complete_transcribed_string = (complete_transcribed_string.replace(r"\par", r"\par\pard ")
        .replace(r"\ql", r"\ql ").replace(r"\qr", r"\qr ").replace(r"\qj", r"\qj ")
        .replace(r"\qc", r"\qc ").replace(r"\b0", r"\b0 ").replace(r"\i0", r"\i0 ")
        .replace(r"\scaps0", r"\scaps0 ").replace(r"\strike0", r"\strike0 ").replace(r"\ul0", r"\ul0 ")
        .replace(r"\sub", r"\sub ").replace(r"\super", r"\super ").replace(r"\keepn", r"\keepn "))
        
        #Sequences of two or more successive spaces will be changed for a single space.
        complete_transcribed_string = re.sub(r"[' ']{2,}", " ", complete_transcribed_string)

        #Any spaces before a line, paragraph, page or section break will be 
        #removed, as you do not want any residual spaces before these.
        for break_pattern in [r"\\line", r"\\par\\pard", r"\\page", r"\\sbkpage"]:
            complete_transcribed_string = re.sub(r"[ ]*(" + break_pattern + r")", r"\1", complete_transcribed_string)

    #If a file name was extracted from the first JPEG Braille scan,
    #then it will be used to name the output file. Otherwise,
    #the "OCR Text Document" will be used instead.
    if OCR_text_file_name:
        ocr_output_file_name = f"{OCR_text_file_name}.{ocr_output_file_format}" 
    else:
        ocr_output_file_name = f"OCR Text Document.{ocr_output_file_format}"
    
    with open(ocr_output_file_name, "w", encoding="utf-8") as f:
        f.write(complete_transcribed_string)
    
    #The function "get_terminal_dimensions()" will return the number of columns 
    #and rows in the console, to allow to properly format the text and dividers.
    columns, lines = get_terminal_dimensions()

    print("\n" + textwrap.fill(f"Successfully generated your document '{ocr_output_file_name}' in the 'BrailleReader' folder.", width = columns))

    input(press_any_key_string)
    
    return json_settings_dictionary
  
  
#The function "get_user_settings()" will retrieve the current settings from the 
#"json_settings_dictionary" and store them into some variables that will be returned.
#If any of these values are invalid, the default setting found in the dictionary 
#"json_default_settings_dictionary" will be used instead.
def get_user_settings(json_settings_dictionary, json_default_settings_dictionary):    

    scan_dpi = json_settings_dictionary["Scan Resolution in DPI"]
    #Reset dpi to the default value of 200 if 
    #the JSON data is invalid or under 100.
    if not (is_valid_positive_int_or_float(scan_dpi) and scan_dpi >= 100):
        scan_dpi = int(json_default_settings_dictionary["Scan Resolution in DPI"])
    #Otherwise its value will be casted to an integer in case it was a float value.
    else:
        scan_dpi = int(scan_dpi)

    brightness_level = json_settings_dictionary["Brightness Level"]
    #Reset brightness level to the default value of 0 
    #(no changes) if the JSON data is invalid. The value 
    #will be casted to an integer in case it was a float value.
    if not is_valid_int_or_float(brightness_level):
        brightness_level = int(json_default_settings_dictionary["Brightness Level"])
    #Otherwise its value will be casted to an integer in case it was a float value.
    else:
        brightness_level = int(brightness_level)

    contrast_level = json_settings_dictionary["Contrast Level"]
    #Reset contrast level to the default value of 1.0 
    #(no changes) if the JSON data is invalid or negative. 
    if not (is_valid_positive_int_or_float(contrast_level)):
        contrast_level = float(json_default_settings_dictionary["Contrast Level"])
    #Otherwise its value will be casted to an float in case it was a integer value.
    else:
        contrast_level = float(contrast_level)

    paper_color_filter_threshold = json_settings_dictionary["Paper Color Filter Threshold"]
    #Reset paper color threshold level to the default value of 255 
    #(no changes) if the JSON data is invalid or negative. The value 
    #will be casted to an integer in case it was a float value.
    if not (is_valid_positive_int_or_float(paper_color_filter_threshold)):
        paper_color_filter_threshold = int(json_default_settings_dictionary["Paper Color Filter Threshold"])
    #Otherwise its value will be casted to an integer in case it was a float value.
    else:
        paper_color_filter_threshold = int(paper_color_filter_threshold)

    current_US_Letter_or_A4_format_string = json_settings_dictionary["A4 or US Letter Format Selection"]
    #If the lowercased and stripped value of 
    #"current_US_Letter_or_A4_format_string"
    #isn't in the list '["us letter", "a4"]',
    #then its value will be set to "US Letter".
    if current_US_Letter_or_A4_format_string.lower().strip() not in ["us letter", "a4"]:
        current_US_Letter_or_A4_format_string = json_default_settings_dictionary["A4 or US Letter Format Selection"]

    braille_cell_line_pixel_width = json_settings_dictionary["Braille Cell Line Pixel Width"]
    #If the value of "braille_cell_line_pixel_width" is invalid, or lesser than or 
    #equal to zero, then the default value of 3 px will be used instead. 
    #The value will be casted to an integer in case it was a float value.
    if not is_valid_positive_non_zero_int_or_float(braille_cell_line_pixel_width):
        braille_cell_line_pixel_width = int(json_default_settings_dictionary["Braille Cell Line Pixel Width"])
    #Otherwise its value will be casted to an integer in case it was a float value.
    else:
        braille_cell_line_pixel_width = int(braille_cell_line_pixel_width)

    braille_cell_line_color_rgb_tuple_string = json_settings_dictionary["Braille Cell Line RGB or Hex Code Color"].lower().strip()
    #The search pattern is comprised of "rgb(", followed by one to three digits, a comma,
    #the presence of zero or one space, a sequence of one to three digits, a comma, the 
    #presence of zero or one space and a final series of one to three digits, followed 
    #by a closing parenthesis.
    rgb_tuple_string_search_hits = re.findall(r"rgb[(]\d{1,3},[ ]?\d{1,3},[ ]?\d{1,3}[)]", 
        braille_cell_line_color_rgb_tuple_string)
    #If the value of "braille_cell_line_color_rgb_tuple_string" wasn't 
    #a properly formatted rgb tuple string (e.g., "rgb(0, 0, 0)"),
    #then the default value of "rgb(200, 200, 200)" will be used 
    #instead.
    if not rgb_tuple_string_search_hits:
        braille_cell_line_color_rgb_tuple_string = json_default_settings_dictionary["Braille Cell Line RGB or Hex Code Color"].lower().strip()

    page_numbers_text_color_rgb_tuple_string = json_settings_dictionary["Page Numbers Font RGB or Hex Code Color"].lower().strip()
    #The search pattern is comprised of "rgb(", followed by one to three digits, a comma,
    #the presence of zero or one space, a sequence of one to three digits, a comma, the 
    #presence of zero or one space and a final series of one to three digits, followed 
    #by a closing parenthesis.
    rgb_tuple_string_search_hits = re.findall(r"rgb[(]\d{1,3},[ ]?\d{1,3},[ ]?\d{1,3}[)]", 
        page_numbers_text_color_rgb_tuple_string)
    #If the value of "page_numbers_text_color_rgb_tuple_string" wasn't 
    #a properly formatted rgb tuple string (e.g., "rgb(0, 0, 0)"),
    #then the default value of "rgb(200, 200, 200)" will be used 
    #instead.
    if not rgb_tuple_string_search_hits:
        page_numbers_text_color_rgb_tuple_string = json_default_settings_dictionary["Braille Cell Line RGB or Hex Code Color"].lower().strip()

    number_of_standard_deviations_for_detecting_dots = json_settings_dictionary["Braille Dot Detection Multiplier"]
    #If the value of "number_of_standard_deviations_for_detecting_dots" 
    #is invalid, then the default value will be used instead. 
    if not is_valid_positive_non_zero_int_or_float(number_of_standard_deviations_for_detecting_dots):
        number_of_standard_deviations_for_detecting_dots = float(json_default_settings_dictionary["Braille Dot Detection Multiplier"])
    #Otherwise its value will be casted to a float in case it was an integer value.
    else:
        number_of_standard_deviations_for_detecting_dots = float(number_of_standard_deviations_for_detecting_dots)

    is_auto_collate_mode_on = json_settings_dictionary["Auto Collate Mode"]
    #If the value of "is_auto_collate_mode_on" isn't a Boolean, 
    #then it will be set to its default value of "False".
    if not isinstance(is_auto_collate_mode_on, bool):
        is_auto_collate_mode_on = json_default_settings_dictionary["Auto Collate Mode"]  
    
    #If the value of "current_braille_mode" isn't one of "grade_I_braille_mode_string", 
    #"extended_grade_I_braille_mode_string" or "coding_braille_mode_string", then it will 
    #be reset to its default value.
    current_braille_mode = json_settings_dictionary["Current Braille Mode"]
    if current_braille_mode not in [grade_I_braille_mode_string, extended_grade_I_braille_mode_string, coding_braille_mode_string]:
        json_default_settings_dictionary["Current Braille Mode"]
    
    generate_notebook_pages_in_duplex_mode = json_settings_dictionary["Generate Notebook Pages in Duplex Mode"]
    #If the value of "generate_notebook_pages_in_duplex_mode" isn't a Boolean, 
    #then it will be set to its default value of "False".
    if not isinstance(generate_notebook_pages_in_duplex_mode, bool):
        generate_notebook_pages_in_duplex_mode = json_default_settings_dictionary["Generate Notebook Pages in Duplex Mode"] 
    
    pdf_quality_percentage = json_settings_dictionary["PDF Document JPEG Image Quality Percentage"]
    #If the value of "pdf_quality_percentage" is invalid, or lesser than one, 
    #then the default value will be used instead. 
    #The value will be casted to an integer in case it was a float value.
    if not is_valid_positive_non_zero_int_or_float(pdf_quality_percentage):
        pdf_quality_percentage = int(json_default_settings_dictionary["PDF Document JPEG Image Quality Percentage"])
    #Otherwise its value will be casted to an integer in case it was a float value.
    else:
        pdf_quality_percentage = int(pdf_quality_percentage)
    
    ocr_output_file_format = str(json_settings_dictionary["OCR Output File Format"]).upper()
    if ocr_output_file_format not in ["RTF", "TXT"]:
        ocr_output_file_format = json_default_settings_dictionary["OCR Output File Format"]
    
    number_of_pages = json_settings_dictionary["Total Number of Notebook Pages to Generate"]
    #If the value of "number_of_pages" is invalid, or lesser than one, 
    #then the default value will be used instead. 
    #The value will be casted to an integer in case it was a float value.
    if not is_valid_positive_non_zero_int_or_float(number_of_pages):
        number_of_pages = int(json_default_settings_dictionary["Total Number of Notebook Pages to Generate"])
    #Otherwise its value will be casted to an integer in case it was a float value.
    else:
        number_of_pages = int(number_of_pages)
        
    starting_page_number = json_settings_dictionary["Notebook Starting Page Number"]
    #If the value of "starting_page_number" is invalid, or lesser than one, 
    #then the default value of one will be used instead. 
    #The value will be casted to an integer in case it was a float value.
    if not is_valid_positive_non_zero_int_or_float(starting_page_number):
        starting_page_number = 1
    #Otherwise its value will be casted to an integer in case it was a float value.
    else:
        starting_page_number = int(starting_page_number)
    
    do_write_page_numbers = json_settings_dictionary["Print Page Numbers Mode"]
    #If the value of "do_write_page_numbers" isn't a Boolean, 
    #then it will be set to its default value of "True".
    if not isinstance(do_write_page_numbers, bool):
        do_write_page_numbers = json_default_settings_dictionary["Print Page Numbers Mode"]  
    
    page_numbers_font_size = json_settings_dictionary["Page Numbers Font Size"]
    #If the value of "page_numbers_font_size" is invalid, or lesser than one, 
    #then the default value will be used instead. 
    #The value will be casted to an integer in case it was a float value.
    if not is_valid_positive_non_zero_int_or_float(page_numbers_font_size):
        page_numbers_font_size = int(json_default_settings_dictionary["Page Numbers Font Size"])
    #Otherwise its value will be casted to an integer in case it was a float value.
    #Otherwise its value will be casted to an integer in case it was a float value.
    else:
        page_numbers_font_size = int(page_numbers_font_size)
    
    page_numbers_font = None
    if not os.path.exists(page_numbers_font_path):
        os.makedirs(page_numbers_font_path)
    #The cover True Type Font file (".ttf") is automatically retrieved
    #within the "Cover font TTF file" folder.
    path_ttf = os.path.join(page_numbers_font_path, "*.ttf")
    ttf_files = glob.glob(path_ttf)
    
    if len(ttf_files) >= 1:
        page_numbers_font = ImageFont.truetype(ttf_files[0], page_numbers_font_size)
    
    #If the lowercased and stripped value of 
    #"current_US_Letter_or_A4_format_string" 
    #is equal to "a4", then the value of 
    #"is_A4_format_selected" will be set 
    #to "True" and the template pixel 
    #dimensions will be set to those of 
    #an A4 page at 300 dpi.    
    if current_US_Letter_or_A4_format_string.lower().strip() == "a4":
        is_A4_format_selected = True
        template_pixel_width_at_300_dpi = 2480
        template_pixel_height_at_300_dpi = 3508   
    #Otherwise, the value of "current_US_Letter_or_A4_format_string"
    #will be set to "US Letter" (in case it didn't correspond to 
    #A4 nor US Letter), the value of "is_A4_format_selected"
    #will be set to "False" and the template pixel dimensions 
    #will be set to those of a US Letter page at 300 dpi.
    else:
        current_US_Letter_or_A4_format_string = "US Letter"
        is_A4_format_selected = False
        template_pixel_width_at_300_dpi = 2550
        template_pixel_height_at_300_dpi = 3300

    #The variable "scan_dpi_correction_factor" will hold the 
    #correction factor to deal with cases where the pages 
    #were scanned at a resolution other than 300 dpi, as 
    #all of the pixel measurements in the template were 
    #done at 300 dpi. It is calculated by dividing the 
    #user's scanning resolution in dpi by the default 
    #300.
    scan_dpi_correction_factor = scan_dpi/300

    #The variable "bottom_y_coordinate_for_scanning_for_black_squares" will hold 
    #the bottom "y" coordinate representing the lower boundary where the black 
    #squares will be screened for in the scans. Setting this value to a higher 
    #pixel value will allow more flexibility when detecting the black squares 
    #on scans of pages that were scaled down while printing, resulting in the 
    #black squares to be pushed down on the page. 
    bottom_y_coordinate_for_scanning_for_black_squares = round(
        275  * scan_dpi_correction_factor)

    return (
        scan_dpi,
        brightness_level,
        contrast_level,
        paper_color_filter_threshold,
        current_US_Letter_or_A4_format_string,
        braille_cell_line_pixel_width,
        braille_cell_line_color_rgb_tuple_string,
        page_numbers_text_color_rgb_tuple_string,
        number_of_standard_deviations_for_detecting_dots,
        generate_notebook_pages_in_duplex_mode,
        number_of_pages,
        starting_page_number,
        do_write_page_numbers,
        page_numbers_font_size,
        page_numbers_font,
        is_A4_format_selected,
        template_pixel_width_at_300_dpi,
        template_pixel_height_at_300_dpi,
        scan_dpi_correction_factor,
        bottom_y_coordinate_for_scanning_for_black_squares,
        pdf_quality_percentage,
        ocr_output_file_format,
        is_auto_collate_mode_on,
        current_braille_mode
    )

#The "get_black_square_measurements_in_template()" function will calculate various 
#coordinates and distances pertaining to the black squares in the template at 
#300 dpi and return them.
def get_black_square_measurements_in_template(template_pixel_width_at_300_dpi, ):
    #The top "y" coordinate of the left black square in the template is set to the
    #value of the quarter inch margin in pixels (at 300 dpi, this means 75 pixels).  
    top_y_black_squares_in_template = quarter_inch_margin_pixels_at_300_dpi
    bottom_y_black_squares_in_template = (quarter_inch_margin_pixels_at_300_dpi + 
        black_square_side_dimension_in_template)
    #The top "y" coordinate of the first row of Braille cells in the 
    #grid pages is set to the equivalent of one inch below the top of 
    #the pages (300 pixels at 300 dpi)
    grid_top_y_in_template = one_inch_in_pixels_at_300_dpi
    #The horizontal distance between the center of the two black squares is 
    #calculated by subtracting the total horizontal margin of 300 pixels and the width 
    #of one black square (as we are measuring from the center of the squares, thereby 
    #excluding the outer halves of the squares) from the width of the canvas.
    horizontal_pixel_distance_between_center_of_the_black_squares_template = (
        template_pixel_width_at_300_dpi - one_inch_in_pixels_at_300_dpi - 
        black_square_side_dimension_in_template)
    #The center "y" coordinate of the black squares on the template is calculated by 
    #adding half the black square side dimension to the top "y" coordinate of the 
    #black squares.
    black_squares_center_y_template = top_y_black_squares_in_template + black_square_side_dimension_in_template/2
    #The vertical pixel distance between the center "y" coordinate of the black squares 
    #and the top of the Braille cell grid is calculated by subtracting the center "y" coordinate 
    #of the black squares ("black_squares_center_y_template") from the grid top "y" 
    #coordinate ("grid_top_y_in_template").
    vertical_pixel_distance_between_center_of_the_black_squares_and_top_of_grid_template = (
        grid_top_y_in_template - black_squares_center_y_template)
        
    return (
        top_y_black_squares_in_template,
        bottom_y_black_squares_in_template,
        grid_top_y_in_template,
        horizontal_pixel_distance_between_center_of_the_black_squares_template,
        black_squares_center_y_template,
        vertical_pixel_distance_between_center_of_the_black_squares_and_top_of_grid_template
        )     
  
#The function "get_number_of_braille_cells_in_grid_width_and_height()" will return 
#the number of Braille cells in each row of the grid, and the number of Braille cells 
#in each column of the grid, which depends on whether the pages were printed in US Letter 
#or A4 format.
def get_number_of_braille_cells_in_grid_width_and_height(is_A4_format_selected):
    if is_A4_format_selected:
        number_of_braille_cells_per_grid_row = 35
        number_of_braille_cells_per_grid_column = 30
    else:
        number_of_braille_cells_per_grid_row = 36
        number_of_braille_cells_per_grid_column = 28
    
    return number_of_braille_cells_per_grid_row, number_of_braille_cells_per_grid_column
  
#The function "generate_notebook_page()" will 
#generate a notebook page and save it as a PDF 
#file, or append it to an existing PDF file.
def generate_notebook_page(
    scan_dpi,
    brightness_level,
    contrast_level,
    paper_color_filter_threshold,
    current_US_Letter_or_A4_format_string,
    braille_cell_line_pixel_width,
    braille_cell_line_color_rgb_tuple_string,
    page_numbers_text_color_rgb_tuple_string,
    generate_notebook_pages_in_duplex_mode,
    current_page_index,
    starting_page_number,
    do_write_page_numbers,
    page_numbers_font_size,
    page_numbers_font,
    is_A4_format_selected,
    template_pixel_width_at_300_dpi,
    template_pixel_height_at_300_dpi,
    scan_dpi_correction_factor,
    bottom_y_coordinate_for_scanning_for_black_squares,
    pdf_quality_percentage):

    #===================================================================================
    #GENERATING CANVAS
    #===================================================================================
    grid_template = Image.new(mode="RGB", 
        size=(template_pixel_width_at_300_dpi, template_pixel_height_at_300_dpi),
        color="rgb(255, 255, 255)")

    grid_template_editable = ImageDraw.Draw(grid_template)

    #===================================================================================
    #DRAWING TEMPLATE GRID
    #===================================================================================        
    
    #The function "get_number_of_braille_cells_in_grid_width_and_height()" will return 
    #the number of Braille cells in each row of the grid, and the number of Braille cells 
    #in each column of the grid, which depends on whether the pages were printed in US Letter 
    #or A4 format.
    number_of_braille_cells_per_grid_row, number_of_braille_cells_per_grid_column = get_number_of_braille_cells_in_grid_width_and_height(is_A4_format_selected)
    
    #If the notebook pages are meant to be printed in simplex mode 
    #("generate_notebook_pages_in_duplex_mode == False"), or if they 
    #will be printed in duplex mode and the current page index is 
    #even, meaning that it is a right-hand page (since the first page 
    #at the index zero is a right-hand page), then the gutter margin 
    #of three quarter inch will be located on the left-hand side 
    #of the page.
    if (not generate_notebook_pages_in_duplex_mode or 
        generate_notebook_pages_in_duplex_mode and current_page_index%2 == 0):
        #===================================================================================
        #TEMPLATE DIMENSIONS CALCULATION
        #===================================================================================    
        #The left "x" coordinate of the left black square in the template is set to the 
        #value of the quarter inch margin in pixels (at 300 dpi, this means 75 pixels).
        left_x_left_black_square_in_template = gutter_margin_pixels_at_300_dpi
        #The right "x" coordinate of the left black square in the template is set to the 
        #sum of the left "x" coordinate of the black square, plus the black square dimension 
        #in pixels in the template.
        right_x_left_black_square_in_template = (left_x_left_black_square_in_template + 
            black_square_side_dimension_in_template)
        #The left "x" coordinate of the right black square in the template is calculated 
        #by subtracting the quarter inch margins in pixels (at 300 dpi) and the black 
        #square dimension in pixels in the template from the total width of the canvas 
        #at 300 dpi.
        left_x_right_black_square_in_template = (template_pixel_width_at_300_dpi - 
            quarter_inch_margin_pixels_at_300_dpi - black_square_side_dimension_in_template)
        #The right "x" coordinate of the right black square in the template is set to the 
        #sum of the left "x" coordinate of the black square, plus the black square dimension 
        #in pixels in the template.
        right_x_right_black_square_in_template = (left_x_right_black_square_in_template + 
            black_square_side_dimension_in_template)
    #If the notebook pages are meant to be printed in duplex mode 
    #and the current page index is odd-numbered, meaning that it 
    #is a left-hand page (since the first page at the index zero 
    #is a right-hand page), then the gutter margin of three quarter 
    #inch will be located on the right-hand side of the page.
    elif generate_notebook_pages_in_duplex_mode:
        if current_page_index%2 != 0:
            #===================================================================================
            #TEMPLATE DIMENSIONS CALCULATION
            #===================================================================================    
            #The left "x" coordinate of the left black square in the template is set to the 
            #value of the quarter inch margin in pixels (at 300 dpi, this means 75 pixels).
            left_x_left_black_square_in_template = quarter_inch_margin_pixels_at_300_dpi
            #The right "x" coordinate of the left black square in the template is set to the 
            #sum of the left "x" coordinate of the black square, plus the black square dimension 
            #in pixels in the template.
            right_x_left_black_square_in_template =  (left_x_left_black_square_in_template + 
                black_square_side_dimension_in_template)
            #The left "x" coordinate of the right black square in the template is calculated 
            #by subtracting the gutter margin in pixels (at 300 dpi) and the black 
            #square dimension in pixels in the template from the total width of the canvas 
            #at 300 dpi.
            left_x_right_black_square_in_template = (template_pixel_width_at_300_dpi - 
                gutter_margin_pixels_at_300_dpi - black_square_side_dimension_in_template)
            #The right "x" coordinate of the right black square in the template is set to the 
            #sum of the left "x" coordinate of the black square, plus the black square dimension 
            #in pixels in the template.
            right_x_right_black_square_in_template = (left_x_right_black_square_in_template + 
                black_square_side_dimension_in_template)
    
    #The "get_black_square_measurements_in_template()" function will calculate various 
    #coordinates and distances pertaining to the black squares in the template at 
    #300 dpi and return them.
    (top_y_black_squares_in_template,
    bottom_y_black_squares_in_template,
    grid_top_y_in_template,
    horizontal_pixel_distance_between_center_of_the_black_squares_template,
    black_squares_center_y_template,
    vertical_pixel_distance_between_center_of_the_black_squares_and_top_of_grid_template
    ) = get_black_square_measurements_in_template(template_pixel_width_at_300_dpi)

    #The left "x" coordinate of the first cell in the Braille cell grid is set to 
    #the value of "left_x_left_black_square_in_template", which is itself 
    #equal to the quarter inch margins in the template (at 300 dpi, this is 75 px).
    grid_left_x_in_template = left_x_left_black_square_in_template
    
    current_braille_cell_left_x = grid_left_x_in_template
    current_braille_cell_top_y = grid_top_y_in_template
    
    for i in range(number_of_braille_cells_per_grid_column):
        for j in range(number_of_braille_cells_per_grid_row):
            #The variable "horizontal_line_y" will hold the "y" coordinates of the two horizontal 
            #lines that will be drawn in the Braille cells. With each iteration of the "for k in range(2):"
            #loop, its value will be adjusted such that it moves down (k+1) times the Braille subcell's 
            #square side dimension ("braille_cell_inner_square_dimension") from the top of the Braille cell.                
            for k in range(2):
                horizontal_line_y = current_braille_cell_top_y + (k + 1) * braille_cell_inner_square_dimension
                
                grid_template_editable.line([(current_braille_cell_left_x, horizontal_line_y),
                (current_braille_cell_left_x + braille_cell_width, horizontal_line_y)], 
                fill=braille_cell_line_color_rgb_tuple_string,
                width=braille_cell_line_pixel_width)

            #The variable "vertical_line_x" will hold the "x" coordinate of the vertical 
            #line that will be drawn in the middle of the Braille cells. Its value is 
            #calculated by adding the Braille subcell's square side dimension 
            #("braille_cell_inner_square_dimension") to the left "x" coordinate 
            #of the Braille cell.
            vertical_line_x = current_braille_cell_left_x + braille_cell_inner_square_dimension
            
            grid_template_editable.line([(vertical_line_x, current_braille_cell_top_y),
            (vertical_line_x, current_braille_cell_top_y + braille_cell_height)], 
            fill=braille_cell_line_color_rgb_tuple_string,
            width=braille_cell_line_pixel_width)
            
            #Black squares are drawn in the top corners of the page, for the segmentation
            #code to be able to align the pages accurately. As such, the outer vertical 
            #edges of the corner squares line up with the center "x" coordinate of the 
            #first and last vertical lines of the grid.
            grid_template_editable.rectangle([(current_braille_cell_left_x, current_braille_cell_top_y),
                (current_braille_cell_left_x + braille_cell_width, current_braille_cell_top_y + braille_cell_height)], 
                outline=braille_cell_line_color_rgb_tuple_string,
                width=braille_cell_line_pixel_width)
                
            #Moving on to the next cell on the same row, so we increment the value of 
            #"current_braille_cell_left_x" by the width of the Braille cells, plus the 
            #horizontal spacer between Braille cells.
            current_braille_cell_left_x += braille_cell_width + horizontal_spacer_between_braille_cells
        
        #Upon finishing to draw a row of Braille cells, the value of "current_braille_cell_left_x"
        #is reset to the left "x" coordinate of the grid of Braille cells and the value of 
        #"current_braille_cell_top_y" is incremented by the height of the Braille cells plus
        #the vertical spacer between Braille cells.
        current_braille_cell_left_x = grid_left_x_in_template
        current_braille_cell_top_y += braille_cell_height + vertical_spacer_between_braille_cells

    #===================================================================================
    #DRAWING TEMPLATE BLACK SQUARES
    #===================================================================================
    #Black squares are drawn in the top corners of the page, for the segmentation
    #code to be able to align the pages accurately. As such, the outer vertical 
    #edges of the corner squares line up with the center "x" coordinate of the 
    #first and last vertical lines of the grid.
    grid_template_editable.rectangle([(left_x_left_black_square_in_template, top_y_black_squares_in_template),
    (right_x_left_black_square_in_template, bottom_y_black_squares_in_template)], fill="Black")

    grid_template_editable.rectangle([(left_x_right_black_square_in_template, top_y_black_squares_in_template), 
    (right_x_right_black_square_in_template, bottom_y_black_squares_in_template)], fill="Black")
     
    #===================================================================================
    #DRAWING PAGE NUMBER
    #===================================================================================
    
    #The page number's middle "y" coordinate is calculated by adding half the difference 
    #between the page height and the current value of "current_braille_cell_top_y", 
    #minus the 25 pixels that were added after the bottom of the last cell to the 
    #current value of "current_braille_cell_top_y".
    page_number_middle_y = (round(current_braille_cell_top_y - vertical_spacer_between_braille_cells + 
        (template_pixel_height_at_300_dpi - current_braille_cell_top_y)/2))
    
    #If the current page index is odd-numbered, then it means that it
    #is a right-hand page, as the first page at index zero is a right-hand
    #page. The page number will then be written in the lower right corner 
    #of the page. Also, if the pages are meant to be printed in simplex 
    #mode, then they will all be right-hand pages with page numbers in 
    #the lower right corners.
    if do_write_page_numbers and (not generate_notebook_pages_in_duplex_mode or current_page_index%2 == 0):
        
        page_number_outer_margin_x = template_pixel_width_at_300_dpi - quarter_inch_margin_pixels_at_300_dpi
        
        grid_template_editable.text((page_number_outer_margin_x, page_number_middle_y),
        str(starting_page_number + current_page_index), fill=page_numbers_text_color_rgb_tuple_string, 
        font=page_numbers_font, font_size=page_numbers_font_size, anchor="rm")
    
    #If the notebook pages are not generated in duplex mode or 
    #if the current page is left-facing (the value of "current_page_index"
    #is odd, as the index 0 corresponds to the page 1, which is right-facing),
    #and if the "do_write_page_numbers" variable is set to "True", then the
    #page numbers will be written with "lm" text anchoring in the lower left 
    #corners of the pages.    
    elif do_write_page_numbers:
        
        page_number_outer_margin_x = quarter_inch_margin_pixels_at_300_dpi

        grid_template_editable.text((page_number_outer_margin_x, page_number_middle_y),
        str(starting_page_number + current_page_index), fill=page_numbers_text_color_rgb_tuple_string, 
        font=page_numbers_font, font_size=page_numbers_font_size, anchor="lm")
    
    #===================================================================================
    #SAVING PDF FILE
    #===================================================================================   
    notebook_pages_path = os.path.join(cwd, f"Notebook Pages ({current_US_Letter_or_A4_format_string}).pdf")
    
    if current_page_index == 0:    
        if os.path.exists(notebook_pages_path):
            os.remove(notebook_pages_path)
        grid_template.save(notebook_pages_path, quality=pdf_quality_percentage, resolution=300)
    else:
        grid_template.save(notebook_pages_path, append=True, quality=pdf_quality_percentage, resolution=300)

    return
    
 
#The function "generate_grid_pdf()" will 
#generate the printable Braille cell grid
#PDF template.
def generate_grid_pdf(json_settings_dictionary, 
        json_default_settings_dictionary): 
    
    #The function "get_user_settings()" will retrieve the current settings from the 
    #"json_settings_dictionary" and store them into some variables that will be returned.
    #If any of these values are invalid, the default setting found in the dictionary 
    #"json_default_settings_dictionary" will be used instead.
    (
        scan_dpi,
        brightness_level,
        contrast_level,
        paper_color_filter_threshold,
        current_US_Letter_or_A4_format_string,
        braille_cell_line_pixel_width,
        braille_cell_line_color_rgb_tuple_string,
        page_numbers_text_color_rgb_tuple_string,
        number_of_standard_deviations_for_detecting_dots,
        generate_notebook_pages_in_duplex_mode,
        number_of_pages,
        starting_page_number,
        do_write_page_numbers,
        page_numbers_font_size,
        page_numbers_font,
        is_A4_format_selected,
        template_pixel_width_at_300_dpi,
        template_pixel_height_at_300_dpi,
        scan_dpi_correction_factor,
        bottom_y_coordinate_for_scanning_for_black_squares,
        pdf_quality_percentage,
        ocr_output_file_format,
        is_auto_collate_mode_on,
        current_braille_mode
    ) = (
        get_user_settings(json_settings_dictionary, 
        json_default_settings_dictionary))
    
    #The function "get_terminal_dimensions()" will return the number of columns 
    #and rows in the console, to allow to properly format the text and dividers.
    columns, lines = get_terminal_dimensions()
    
    print("\n\n" + textwrap.fill(f"Currently generating a total of {number_of_pages} Braille notebook page{'s' * (number_of_pages > 1)} in {current_US_Letter_or_A4_format_string} format:", width = columns))
    print("")
    
    #The function "generate_notebook_page()" will 
    #generate a notebook page and save it as a PDF 
    #file, or append it to an existing PDF file.
    with alive_bar(number_of_pages) as bar:
        for i in range(number_of_pages):
                    
            generate_notebook_page(
                scan_dpi,
                brightness_level,
                contrast_level,
                paper_color_filter_threshold,
                current_US_Letter_or_A4_format_string,
                braille_cell_line_pixel_width,
                braille_cell_line_color_rgb_tuple_string,
                page_numbers_text_color_rgb_tuple_string,
                generate_notebook_pages_in_duplex_mode,
                i,
                starting_page_number,
                do_write_page_numbers,
                page_numbers_font_size,
                page_numbers_font,
                is_A4_format_selected,
                template_pixel_width_at_300_dpi,
                template_pixel_height_at_300_dpi,
                scan_dpi_correction_factor,
                bottom_y_coordinate_for_scanning_for_black_squares,
                pdf_quality_percentage
            )
            
            bar()

    #The function "get_terminal_dimensions()" will return the number of columns 
    #and rows in the console, to allow to properly format the text and dividers.
    columns, lines = get_terminal_dimensions()

    print("\n" + textwrap.fill(f"Successfully generated your {current_US_Letter_or_A4_format_string} blank notebook pages PDF document in the 'BrailleReader' folder.", width = columns))

    input(press_any_key_string)
    
    return json_settings_dictionary


#The "set_dpi()" function will set the 
#resolution at which the scans were made.
def set_dpi(json_settings_key, json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name):

    global is_in_sub_submenu
    is_in_sub_submenu = True

    while is_in_sub_submenu:
        try:
            #The "clear_screen()" function will clear the CLI screen
            #using the appropriate command depending on the operating system.
            clear_screen()

            print("=== Set the Scan Resolution in DPI ===\n\n")

            #The function "get_terminal_dimensions()" will return the number of columns 
            #and rows in the console, to allow to properly format the text and dividers.
            columns, lines = get_terminal_dimensions()

            print(f"Current Setting: {json_settings_dictionary[json_settings_key]} | Default: {json_default_settings_dictionary[json_settings_key]}.\n")

            textwrapped_instructions_string = textwrap.fill(dpi_setting_comment_string, width=columns)
            textwrapped_input_string = textwrap.fill("Enter the DPI resolution of the scans (integer value 100 or above), or select one of the above options:", width=columns)

            print(textwrapped_instructions_string + " ")
            print(f"\n[r] Reset to the Default Setting\n[b] Scan Processing Settings Menu\n[m] Main Menu\n[q] Quit\n")
            choice = input(textwrapped_input_string + " ").strip().lower()

            if choice == "":
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("").
                continue
            elif choice == "m":
                #The function "back_to_main_menu_function()"
                #will set the Boolean flags "is_in_submenu" and 
                #"is_in_sub_submenu" to "False", which will break the submenu
                #"while" loops and return to the main menu.
                back_to_main_menu_function(json_settings_dictionary)
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("m").
                continue
            elif choice == "b":
                is_in_sub_submenu = False
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("b").
                continue
            elif choice == "r":
                #The "reset_to_default_setting()" function will reset the setting to its default value
                #found while accessing the value of the "json_default_settings_dictionary" dictionary 
                #with the key "setting_label_key". 
                #The "True" return value (if used) will break the submenu
                #loop and allow to return to the main menu or
                #the nested menu.
                json_settings_dictionary = reset_to_default_setting(json_settings_key, json_settings_dictionary, 
                    json_default_settings_dictionary, json_settings_file_path_name)
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("r").
                continue
            elif choice == "q":
                quit_function()
            user_input = int(choice)
            if user_input >= 100:
                #The "set_numeric_setting()" function will set the value of the setting found while accessing
                #the "json_settings_dictionary" dictionary with the key "setting_label_key" to the provided
                #value ("setting_value"). 
                json_settings_dictionary = set_numeric_setting(user_input, json_settings_key, json_settings_dictionary, 
                json_settings_file_path_name)
            else:
                input("\nInvalid choice, press any key to continue.") 
        except ValueError:
            input("\nInvalid choice, press any key to continue.")
    return json_settings_dictionary


def set_braille_dot_detection_multiplier(json_settings_key, json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name):

    global is_in_sub_submenu
    is_in_sub_submenu = True

    while is_in_sub_submenu:
        try:
            #The "clear_screen()" function will clear the CLI screen
            #using the appropriate command depending on the operating system.
            clear_screen()

            print("=== Set the Braille Dot Detection Multiplier ===\n\n")

            #The function "get_terminal_dimensions()" will return the number of columns 
            #and rows in the console, to allow to properly format the text and dividers.
            columns, lines = get_terminal_dimensions()

            print(f"Current Setting: {json_settings_dictionary[json_settings_key]} | Default: {json_default_settings_dictionary[json_settings_key]}.\n")

            textwrapped_instructions_string = textwrap.fill(number_of_standard_deviations_for_detecting_dots_comment_string, width=columns)
            textwrapped_input_string = textwrap.fill("Enter the multiplier (above zero), or select one of the above options:", width=columns)

            print(textwrapped_instructions_string + " ")
            print(f"\n[r] Reset to the Default Setting\n[b] Scan Processing Settings Menu\n[m] Main Menu\n[q] Quit\n")
            choice = input(textwrapped_input_string + " ").strip().lower()

            if choice == "":
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("").
                continue
            elif choice == "m":
                #The function "back_to_main_menu_function()"
                #will set the Boolean flags "is_in_submenu" and 
                #"is_in_sub_submenu" to "False", which will break the submenu
                #"while" loops and return to the main menu.
                back_to_main_menu_function(json_settings_dictionary)
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("m").
                continue
            elif choice == "b":
                is_in_sub_submenu = False
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("b").
                continue
            elif choice == "r":
                #The "reset_to_default_setting()" function will reset the setting to its default value
                #found while accessing the value of the "json_default_settings_dictionary" dictionary 
                #with the key "setting_label_key". 
                #The "True" return value (if used) will break the submenu
                #loop and allow to return to the main menu or
                #the nested menu.
                json_settings_dictionary = reset_to_default_setting(json_settings_key, json_settings_dictionary, 
                    json_default_settings_dictionary, json_settings_file_path_name)
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("r").
                continue
            elif choice == "q":
                quit_function()
            user_input = float(choice)
            if user_input > 0:
                #The "set_numeric_setting()" function will set the value of the setting found while accessing
                #the "json_settings_dictionary" dictionary with the key "setting_label_key" to the provided
                #value ("setting_value"). 
                json_settings_dictionary = set_numeric_setting(user_input, json_settings_key, json_settings_dictionary, 
                json_settings_file_path_name)
            else:
                input("\nInvalid choice, press any key to continue.") 
        except ValueError:
            input("\nInvalid choice, press any key to continue.")
    return json_settings_dictionary


#The "set_brightness_level()" function will set 
#the number of RGB units that will be applied to 
#each channel during the brightness transformation.
def set_brightness_level(json_settings_key, json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name):

    global is_in_sub_submenu
    is_in_sub_submenu = True

    while is_in_sub_submenu:
        try:
            #The "clear_screen()" function will clear the CLI screen
            #using the appropriate command depending on the operating system.
            clear_screen()

            print("=== Set the Brightness Level ===\n\n")

            #The function "get_terminal_dimensions()" will return the number of columns 
            #and rows in the console, to allow to properly format the text and dividers.
            columns, lines = get_terminal_dimensions()

            print(f"Current Setting: {json_settings_dictionary[json_settings_key]} | Default: {json_default_settings_dictionary[json_settings_key]}.\n")

            textwrapped_instructions_string = textwrap.fill(brightness_level_comment_string, width=columns)
            textwrapped_input_string = textwrap.fill("Enter the brightness level (integer value between -255 and 255, with a value of zero resulting in no brightness adjustments), or select one of the above options:", width=columns)

            print(textwrapped_instructions_string + " ")
            print(f"\n[r] Reset to the Default Setting\n[b] Scan Processing Settings Menu\n[m] Main Menu\n[q] Quit\n")
            choice = input(textwrapped_input_string + " ").strip().lower()

            if choice == "":
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("").
                continue
            elif choice == "m":
                #The function "back_to_main_menu_function()"
                #will set the Boolean flags "is_in_submenu" and 
                #"is_in_sub_submenu" to "False", which will break the submenu
                #"while" loops and return to the main menu.
                back_to_main_menu_function(json_settings_dictionary)
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("m").
                continue
            elif choice == "b":
                is_in_sub_submenu = False
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("b").
                continue
            elif choice == "r":
                #The "reset_to_default_setting()" function will reset the setting to its default value
                #found while accessing the value of the "json_default_settings_dictionary" dictionary 
                #with the key "setting_label_key". 
                #The "True" return value (if used) will break the submenu
                #loop and allow to return to the main menu or
                #the nested menu.
                json_settings_dictionary = reset_to_default_setting(json_settings_key, json_settings_dictionary, 
                    json_default_settings_dictionary, json_settings_file_path_name)
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("r").
                continue
            elif choice == "q":
                quit_function()
            user_input = int(choice)
            if user_input >= -255 and user_input <= 255:
                #The "set_numeric_setting()" function will set the value of the setting found while accessing
                #the "json_settings_dictionary" dictionary with the key "setting_label_key" to the provided
                #value ("setting_value"). 
                json_settings_dictionary = set_numeric_setting(user_input, json_settings_key, json_settings_dictionary, 
                json_settings_file_path_name)
            else:
                input("\nInvalid choice, press any key to continue.") 
        except ValueError:
            input("\nInvalid choice, press any key to continue.")
    return json_settings_dictionary


#The "set_contrast_level()" function will set 
#the number of RGB units that will be applied to 
#each channel during the brightness transformation.
def set_contrast_level(json_settings_key, json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name):

    global is_in_sub_submenu
    is_in_sub_submenu = True

    while is_in_sub_submenu:
        try:
            #The "clear_screen()" function will clear the CLI screen
            #using the appropriate command depending on the operating system.
            clear_screen()

            print("=== Set the Contrast Level ===\n\n")

            #The function "get_terminal_dimensions()" will return the number of columns 
            #and rows in the console, to allow to properly format the text and dividers.
            columns, lines = get_terminal_dimensions()

            print(f"Current Setting: {json_settings_dictionary[json_settings_key]} | Default: {json_default_settings_dictionary[json_settings_key]}.\n")

            textwrapped_instructions_string = textwrap.fill(contrast_level_comment_string, width=columns)
            textwrapped_input_string = textwrap.fill("Enter the contrast level (zero and above, with 1.0 resulting in no contrast adjustments), or select one of the above options:", width=columns)

            print(textwrapped_instructions_string + " ")
            print(f"\n[r] Reset to the Default Setting\n[b] Scan Processing Settings Menu\n[m] Main Menu\n[q] Quit\n")
            choice = input(textwrapped_input_string + " ").strip().lower()

            if choice == "":
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("").
                continue
            elif choice == "m":
                #The function "back_to_main_menu_function()"
                #will set the Boolean flags "is_in_submenu" and 
                #"is_in_sub_submenu" to "False", which will break the submenu
                #"while" loops and return to the main menu.
                back_to_main_menu_function(json_settings_dictionary)
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("m").
                continue
            elif choice == "b":
                is_in_sub_submenu = False
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("b").
                continue
            elif choice == "r":
                #The "reset_to_default_setting()" function will reset the setting to its default value
                #found while accessing the value of the "json_default_settings_dictionary" dictionary 
                #with the key "setting_label_key". 
                #The "True" return value (if used) will break the submenu
                #loop and allow to return to the main menu or
                #the nested menu.
                json_settings_dictionary = reset_to_default_setting(json_settings_key, json_settings_dictionary, 
                    json_default_settings_dictionary, json_settings_file_path_name)
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("r").
                continue
            elif choice == "q":
                quit_function()
            user_input = float(choice)
            if user_input >= 0:
                #The "set_numeric_setting()" function will set the value of the setting found while accessing
                #the "json_settings_dictionary" dictionary with the key "setting_label_key" to the provided
                #value ("setting_value"). 
                json_settings_dictionary = set_numeric_setting(user_input, json_settings_key, json_settings_dictionary, 
                json_settings_file_path_name)
            else:
                input("\nInvalid choice, press any key to continue.") 
        except ValueError:
            input("\nInvalid choice, press any key to continue.")
    return json_settings_dictionary


#The "set_paper_color_grayscale_filter_threshold()" function will set 
#the RGB channel value above which it will be set to 255.
def set_paper_color_grayscale_filter_threshold(json_settings_key, json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name):

    global is_in_sub_submenu
    is_in_sub_submenu = True

    while is_in_sub_submenu:
        try:
            #The "clear_screen()" function will clear the CLI screen
            #using the appropriate command depending on the operating system.
            clear_screen()

            print("=== Set the Paper Color Filter Threshold ===\n\n")

            #The function "get_terminal_dimensions()" will return the number of columns 
            #and rows in the console, to allow to properly format the text and dividers.
            columns, lines = get_terminal_dimensions()

            print(f"Current Setting: {json_settings_dictionary[json_settings_key]} | Default: {json_default_settings_dictionary[json_settings_key]}.\n")

            textwrapped_instructions_string = textwrap.fill(paper_color_filter_threshold_comment_string, width=columns)
            textwrapped_input_string = textwrap.fill("Enter the threshold value (integer between 0 and 255, with 255 resulting in no filter adjustments), or select one of the above options:", width=columns)

            print(textwrapped_instructions_string + " ")
            print(f"\n[r] Reset to the Default Setting\n[b] Scan Processing Settings Menu\n[m] Main Menu\n[q] Quit\n")
            choice = input(textwrapped_input_string + " ").strip().lower()

            if choice == "":
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("").
                continue
            elif choice == "m":
                #The function "back_to_main_menu_function()"
                #will set the Boolean flags "is_in_submenu" and 
                #"is_in_sub_submenu" to "False", which will break the submenu
                #"while" loops and return to the main menu.
                back_to_main_menu_function(json_settings_dictionary)
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("m").
                continue
            elif choice == "b":
                is_in_sub_submenu = False
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("b").
                continue
            elif choice == "r":
                #The "reset_to_default_setting()" function will reset the setting to its default value
                #found while accessing the value of the "json_default_settings_dictionary" dictionary 
                #with the key "setting_label_key". 
                #The "True" return value (if used) will break the submenu
                #loop and allow to return to the main menu or
                #the nested menu.
                json_settings_dictionary = reset_to_default_setting(json_settings_key, json_settings_dictionary, 
                    json_default_settings_dictionary, json_settings_file_path_name)
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("r").
                continue
            elif choice == "q":
                quit_function()
            user_input = int(choice)
            if user_input >= 0 and user_input <= 255:
                #The "set_numeric_setting()" function will set the value of the setting found while accessing
                #the "json_settings_dictionary" dictionary with the key "setting_label_key" to the provided
                #value ("setting_value"). 
                json_settings_dictionary = set_numeric_setting(user_input, json_settings_key, json_settings_dictionary, 
                json_settings_file_path_name)
            else:
                input("\nInvalid choice, press any key to continue.") 
        except ValueError:
            input("\nInvalid choice, press any key to continue.")
    return json_settings_dictionary


def set_ocr_output_file_format(json_settings_key, json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name):

    global is_in_sub_submenu
    is_in_sub_submenu = True

    while is_in_sub_submenu:
        try:
            #The "clear_screen()" function will clear the CLI screen
            #using the appropriate command depending on the operating system.
            clear_screen()

            print("=== Set the OCR Output File Format ===\n\n")

            #The function "get_terminal_dimensions()" will return the number of columns 
            #and rows in the console, to allow to properly format the text and dividers.
            columns, lines = get_terminal_dimensions()

            print(f"Current Setting: {json_settings_dictionary[json_settings_key]} | Default: {json_default_settings_dictionary[json_settings_key]}.\n")

            textwrapped_instructions_string = textwrap.fill(ocr_output_file_format_comment_string, width=columns)
            textwrapped_input_string = textwrap.fill("Enter the output format (1 for RTF or 2 for TXT), or select one of the above options:", width=columns)

            print(textwrapped_instructions_string + " ")
            print(f"\n[r] Reset to the Default Setting\n[b] Scan Processing Settings Menu\n[m] Main Menu\n[q] Quit\n")
            choice = input(textwrapped_input_string + " ").strip().lower()

            if choice == "":
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("").
                continue
            elif choice == "m":
                #The function "back_to_main_menu_function()"
                #will set the Boolean flags "is_in_submenu" and 
                #"is_in_sub_submenu" to "False", which will break the submenu
                #"while" loops and return to the main menu.
                back_to_main_menu_function(json_settings_dictionary)
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("m").
                continue
            elif choice == "b":
                is_in_sub_submenu = False
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("b").
                continue
            elif choice == "r":
                #The "reset_to_default_setting()" function will reset the setting to its default value
                #found while accessing the value of the "json_default_settings_dictionary" dictionary 
                #with the key "setting_label_key". 
                #The "True" return value (if used) will break the submenu
                #loop and allow to return to the main menu or
                #the nested menu.
                json_settings_dictionary = reset_to_default_setting(json_settings_key, json_settings_dictionary, 
                    json_default_settings_dictionary, json_settings_file_path_name)
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("r").
                continue
            elif choice == "q":
                quit_function()
            user_input = int(choice)
            #The user will chose the OCR output file format using the numbers 1 ("RTF") or 2 ("TXT"), which 
            #will be used as keys to access the "dict_of_ocr_output_file_format_number_keys_to_string_values"
            #dictionary and retrieve the corresponding file format string.
            if user_input in [1, 2]:
                setting_value = dict_of_ocr_output_file_format_number_keys_to_string_values[user_input] 
                json_settings_dictionary[json_settings_key] = setting_value
                #The function "atomic_save()" will create a temporary JSON file with the updated changes.
                #If the files is created successfully, then the files will be swapped. If a problem is 
                #encountered, the temp file will be unlinked and an error log will be reported.
                atomic_save(json_settings_dictionary, json_settings_file_path_name)   
            else:
                input("\nInvalid choice, press any key to continue.") 
        except ValueError:
            input("\nInvalid choice, press any key to continue.")
    return json_settings_dictionary
    
    
def set_current_braille_mode(json_settings_key, json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name):

    global is_in_sub_submenu
    is_in_sub_submenu = True

    while is_in_sub_submenu:
        try:
            #The "clear_screen()" function will clear the CLI screen
            #using the appropriate command depending on the operating system.
            clear_screen()

            print("=== Set the Current Braille Mode ===\n\n")

            #The function "get_terminal_dimensions()" will return the number of columns 
            #and rows in the console, to allow to properly format the text and dividers.
            columns, lines = get_terminal_dimensions()

            print(f"Current Setting: {json_settings_dictionary[json_settings_key]} | Default: {json_default_settings_dictionary[json_settings_key]}.\n")

            textwrapped_instructions_string = textwrap.fill(current_braille_mode_comment_string, width=columns)
            textwrapped_input_string = textwrap.fill("Enter the Braille mode number (1, 2 or 3), or select one of the above options:", width=columns)

            print(textwrapped_instructions_string + " ")
            print(f"\n[r] Reset to the Default Setting\n[b] Scan Processing Settings Menu\n[m] Main Menu\n[q] Quit\n")
            choice = input(textwrapped_input_string + " ").strip().lower()

            if choice == "":
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("").
                continue
            elif choice == "m":
                #The function "back_to_main_menu_function()"
                #will set the Boolean flags "is_in_submenu" and 
                #"is_in_sub_submenu" to "False", which will break the submenu
                #"while" loops and return to the main menu.
                back_to_main_menu_function(json_settings_dictionary)
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("m").
                continue
            elif choice == "b":
                is_in_sub_submenu = False
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("b").
                continue
            elif choice == "r":
                #The "reset_to_default_setting()" function will reset the setting to its default value
                #found while accessing the value of the "json_default_settings_dictionary" dictionary 
                #with the key "setting_label_key". 
                #The "True" return value (if used) will break the submenu
                #loop and allow to return to the main menu or
                #the nested menu.
                json_settings_dictionary = reset_to_default_setting(json_settings_key, json_settings_dictionary, 
                    json_default_settings_dictionary, json_settings_file_path_name)
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("r").
                continue
            elif choice == "q":
                quit_function()
            user_input = int(choice)
            #The user will chose the Braille mode using the numbers 1-3, which will be used 
            #as keys to access the "dict_of_coding_mode_number_keys_to_coding_mode_string_values"
            #dictionary and retrieve the corresponding Braile mode's label string.
            if user_input in [1, 2, 3]:
                setting_value = dict_of_coding_mode_number_keys_to_coding_mode_string_values[user_input] 
                json_settings_dictionary[json_settings_key] = setting_value
                #The function "atomic_save()" will create a temporary JSON file with the updated changes.
                #If the files is created successfully, then the files will be swapped. If a problem is 
                #encountered, the temp file will be unlinked and an error log will be reported.
                atomic_save(json_settings_dictionary, json_settings_file_path_name)   
            else:
                input("\nInvalid choice, press any key to continue.") 
        except ValueError:
            input("\nInvalid choice, press any key to continue.")
    return json_settings_dictionary   

#The "scan_processing_settings_menu()" function will run a "while is_in_submenu"
#loop that will allow the user to navigate the menu, and the loop will 
#be broken out of when they select the "Quit" option.
def scan_processing_settings_menu(json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name):

    global is_in_submenu
    is_in_submenu = True

    while is_in_submenu:
        #The "clear_screen()" function will clear the CLI screen
        #using the appropriate command depending on the operating system.
        clear_screen()

        #The function "get_terminal_dimensions()" will return the number of columns 
        #and rows in the console, to allow to properly format the text and dividers.
        columns, lines = get_terminal_dimensions()

        textwrapped_toggle_string = textwrap.fill(auto_collate_mode_comment_string, width=columns)

        if (json_settings_dictionary["Auto Collate Mode"]):
            auto_collate_mode_state = "ON"
        else:
            auto_collate_mode_state = "OFF"

        scan_processing_settings_menu_actions_dict = {
        "1": [f"Scan Resolution in DPI ({json_settings_dictionary["Scan Resolution in DPI"]})", set_dpi, ("Scan Resolution in DPI", json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name)],
        "2": [f"Braille Dot Detection Multiplier ({json_settings_dictionary["Braille Dot Detection Multiplier"]})", set_braille_dot_detection_multiplier, ("Braille Dot Detection Multiplier", json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name)], 
        "3": [f"Brightness Level ({json_settings_dictionary["Brightness Level"]})", set_brightness_level, ("Brightness Level", json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name)],
        "4": [f"Contrast Level ({json_settings_dictionary["Contrast Level"]})", set_contrast_level, ("Contrast Level", json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name)],
        "5": [f"Paper Color Filter Threshold ({json_settings_dictionary["Paper Color Filter Threshold"]})", set_paper_color_grayscale_filter_threshold, ("Paper Color Filter Threshold", json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name)],
        "6": [f"OCR Output File Format ({json_settings_dictionary["OCR Output File Format"]})", set_ocr_output_file_format, ("OCR Output File Format", json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name)],
        "7": [f"Current Braille Mode ({json_settings_dictionary["Current Braille Mode"]})", set_current_braille_mode, ("Current Braille Mode", json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name)],
        "t": ["Toggle Auto Collate Mode On/Off", toggle_boolean_setting, ("Auto Collate Mode", json_settings_dictionary, json_settings_file_path_name)],
        "m": ["Main Menu", back_to_main_menu_function, (json_settings_dictionary,)],
        "q": ["Quit", quit_function, ()]}

        #The function "textwrap_action_strings_in_menu_action_dict()", which takes in 
        #a menu action dictionary comprised of one character keys and values made up
        #of a three-member tuple (action string, function, function arguments).
        #The action strings ("value[0]") will be textwrapped and the modified
        #dictionary will be returned.
        scan_processing_settings_menu_actions_dict = textwrap_action_strings_in_menu_action_dict(scan_processing_settings_menu_actions_dict)

        print("=== Scan Processing Settings Menu ===\n\n")

        #The function "get_terminal_dimensions()" will return the number of columns 
        #and rows in the console, to allow to properly format the text and dividers.
        columns, lines = get_terminal_dimensions()

        print(f"Auto collate mode is currently turned {auto_collate_mode_state}{" (Default value)" * (not json_settings_dictionary["Auto Collate Mode"])}.\n")

        print(textwrapped_toggle_string + "\n")

        print(textwrap.fill("This menu will allow you to specify the settings for the Optical Character Recognition (OCR) of the Braille scans. Further details are available in the submenu options, or in the 'README.txt' file.", width=columns) + "\n")

        #The function "run_menu" will retrieve and call the function
        #at the appropriate choice key in the "menu_actions_dict"
        json_settings_dictionary = run_menu(scan_processing_settings_menu_actions_dict, json_settings_dictionary)
    return json_settings_dictionary 


def set_total_number_of_notebook_pages_to_generate(json_settings_key, json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name):

    global is_in_sub_submenu
    is_in_sub_submenu = True

    while is_in_sub_submenu:
        try:
            #The "clear_screen()" function will clear the CLI screen
            #using the appropriate command depending on the operating system.
            clear_screen()

            print("=== Set the Total Number of Notebook Pages to Generate ===\n\n")

            #The function "get_terminal_dimensions()" will return the number of columns 
            #and rows in the console, to allow to properly format the text and dividers.
            columns, lines = get_terminal_dimensions()

            print(f"Current Setting: {json_settings_dictionary[json_settings_key]} | Default: {json_default_settings_dictionary[json_settings_key]}.\n")

            textwrapped_instructions_string = textwrap.fill(number_of_pages_comment_string, width=columns)
            textwrapped_input_string = textwrap.fill("Enter the total number of pages (integer above zero), or select one of the above options:", width=columns)

            print(textwrapped_instructions_string + " ")
            print(f"\n[r] Reset to the Default Setting\n[b] Braille Notebook Pages PDF Settings Menu\n[m] Main Menu\n[q] Quit\n")
            choice = input(textwrapped_input_string + " ").strip().lower()

            if choice == "":
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("").
                continue
            elif choice == "m":
                #The function "back_to_main_menu_function()"
                #will set the Boolean flags "is_in_submenu" and 
                #"is_in_sub_submenu" to "False", which will break the submenu
                #"while" loops and return to the main menu.
                back_to_main_menu_function(json_settings_dictionary)
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("m").
                continue
            elif choice == "b":
                is_in_sub_submenu = False
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("b").
                continue
            elif choice == "r":
                #The "reset_to_default_setting()" function will reset the setting to its default value
                #found while accessing the value of the "json_default_settings_dictionary" dictionary 
                #with the key "setting_label_key". 
                #The "True" return value (if used) will break the submenu
                #loop and allow to return to the main menu or
                #the nested menu.
                json_settings_dictionary = reset_to_default_setting(json_settings_key, json_settings_dictionary, 
                    json_default_settings_dictionary, json_settings_file_path_name)
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("r").
                continue
            elif choice == "q":
                quit_function()
            user_input = int(choice)
            if user_input > 0:
                #The "set_numeric_setting()" function will set the value of the setting found while accessing
                #the "json_settings_dictionary" dictionary with the key "setting_label_key" to the provided
                #value ("setting_value"). 
                json_settings_dictionary = set_numeric_setting(user_input, json_settings_key, json_settings_dictionary, 
                json_settings_file_path_name)
            else:
                input("\nInvalid choice, press any key to continue.") 
        except ValueError:
            input("\nInvalid choice, press any key to continue.")
    return json_settings_dictionary


def set_notebook_starting_page_number(json_settings_key, json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name):

    global is_in_sub_submenu
    is_in_sub_submenu = True

    while is_in_sub_submenu:
        try:
            #The "clear_screen()" function will clear the CLI screen
            #using the appropriate command depending on the operating system.
            clear_screen()

            print("=== Set the Notebook Starting Page Number ===\n\n")

            #The function "get_terminal_dimensions()" will return the number of columns 
            #and rows in the console, to allow to properly format the text and dividers.
            columns, lines = get_terminal_dimensions()

            print(f"Current Setting: {json_settings_dictionary[json_settings_key]} | Default: {json_default_settings_dictionary[json_settings_key]}.\n")

            textwrapped_instructions_string = textwrap.fill(starting_page_number_comment_string, width=columns)
            textwrapped_input_string = textwrap.fill("Enter the starting page number (integer above zero), or select one of the above options:", width=columns)

            print(textwrapped_instructions_string + " ")
            print(f"\n[r] Reset to the Default Setting\n[b] Braille Notebook Pages PDF Settings Menu\n[m] Main Menu\n[q] Quit\n")
            choice = input(textwrapped_input_string + " ").strip().lower()

            if choice == "":
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("").
                continue
            elif choice == "m":
                #The function "back_to_main_menu_function()"
                #will set the Boolean flags "is_in_submenu" and 
                #"is_in_sub_submenu" to "False", which will break the submenu
                #"while" loops and return to the main menu.
                back_to_main_menu_function(json_settings_dictionary)
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("m").
                continue
            elif choice == "b":
                is_in_sub_submenu = False
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("b").
                continue
            elif choice == "r":
                #The "reset_to_default_setting()" function will reset the setting to its default value
                #found while accessing the value of the "json_default_settings_dictionary" dictionary 
                #with the key "setting_label_key". 
                #The "True" return value (if used) will break the submenu
                #loop and allow to return to the main menu or
                #the nested menu.
                json_settings_dictionary = reset_to_default_setting(json_settings_key, json_settings_dictionary, 
                    json_default_settings_dictionary, json_settings_file_path_name)
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("r").
                continue
            elif choice == "q":
                quit_function()
            user_input = int(choice)
            if user_input > 0:
                #The "set_numeric_setting()" function will set the value of the setting found while accessing
                #the "json_settings_dictionary" dictionary with the key "setting_label_key" to the provided
                #value ("setting_value"). 
                json_settings_dictionary = set_numeric_setting(user_input, json_settings_key, json_settings_dictionary, 
                json_settings_file_path_name)
            else:
                input("\nInvalid choice, press any key to continue.") 
        except ValueError:
            input("\nInvalid choice, press any key to continue.")
    return json_settings_dictionary


def set_a4_or_us_letter_format(json_settings_key, json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name):

    global is_in_sub_submenu
    is_in_sub_submenu = True

    while is_in_sub_submenu:
        try:
            #The "clear_screen()" function will clear the CLI screen
            #using the appropriate command depending on the operating system.
            clear_screen()

            print("=== Set the A4 or US Letter Format Selection ===\n\n")

            #The function "get_terminal_dimensions()" will return the number of columns 
            #and rows in the console, to allow to properly format the text and dividers.
            columns, lines = get_terminal_dimensions()

            print(f"Current Setting: {json_settings_dictionary[json_settings_key]} | Default: {json_default_settings_dictionary[json_settings_key]}.\n")

            textwrapped_instructions_string = textwrap.fill(current_US_Letter_or_A4_format_string_comment_string, width=columns)
            textwrapped_input_string = textwrap.fill("Enter the page format (1 for US Letter or 2 for A4), or select one of the above options:", width=columns)

            print(textwrapped_instructions_string + " ")
            print(f"\n[r] Reset to the Default Setting\n[b] Braille Notebook Pages PDF Settings Menu\n[m] Main Menu\n[q] Quit\n")
            choice = input(textwrapped_input_string + " ").strip().lower()

            if choice == "":
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("").
                continue
            elif choice == "m":
                #The function "back_to_main_menu_function()"
                #will set the Boolean flags "is_in_submenu" and 
                #"is_in_sub_submenu" to "False", which will break the submenu
                #"while" loops and return to the main menu.
                back_to_main_menu_function(json_settings_dictionary)
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("m").
                continue
            elif choice == "b":
                is_in_sub_submenu = False
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("b").
                continue
            elif choice == "r":
                #The "reset_to_default_setting()" function will reset the setting to its default value
                #found while accessing the value of the "json_default_settings_dictionary" dictionary 
                #with the key "setting_label_key". 
                #The "True" return value (if used) will break the submenu
                #loop and allow to return to the main menu or
                #the nested menu.
                json_settings_dictionary = reset_to_default_setting(json_settings_key, json_settings_dictionary, 
                    json_default_settings_dictionary, json_settings_file_path_name)
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("r").
                continue
            elif choice == "q":
                quit_function()
            user_input = int(choice)
            #The user will chose the page format using the numbers 1 or 2, which will be used 
            #as keys to access the "dict_of_a4_us_letter_format_number_keys_to_string_values"
            #dictionary and retrieve the corresponding Braile mode's label string, where 
            #"US Letter" maps to the key 1 and "A4" to 2.
            if user_input in [1, 2]:
                setting_value = dict_of_a4_us_letter_format_number_keys_to_string_values[user_input] 
                json_settings_dictionary[json_settings_key] = setting_value
                #The function "atomic_save()" will create a temporary JSON file with the updated changes.
                #If the files is created successfully, then the files will be swapped. If a problem is 
                #encountered, the temp file will be unlinked and an error log will be reported.
                atomic_save(json_settings_dictionary, json_settings_file_path_name)   
            else:
                input("\nInvalid choice, press any key to continue.") 
        except ValueError:
            input("\nInvalid choice, press any key to continue.")
    return json_settings_dictionary 


def set_braille_cell_line_pixel_width(json_settings_key, json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name):

    global is_in_sub_submenu
    is_in_sub_submenu = True

    while is_in_sub_submenu:
        try:
            #The "clear_screen()" function will clear the CLI screen
            #using the appropriate command depending on the operating system.
            clear_screen()

            print("=== Set the Braille Cell Line Pixel Width ===\n\n")

            #The function "get_terminal_dimensions()" will return the number of columns 
            #and rows in the console, to allow to properly format the text and dividers.
            columns, lines = get_terminal_dimensions()

            print(f"Current Setting: {json_settings_dictionary[json_settings_key]} | Default: {json_default_settings_dictionary[json_settings_key]}.\n")

            textwrapped_instructions_string = textwrap.fill(braille_cell_line_pixel_width_comment_string, width=columns)
            textwrapped_input_string = textwrap.fill("Enter the Braille cell line width (integer above zero), or select one of the above options:", width=columns)

            print(textwrapped_instructions_string + " ")
            print(f"\n[r] Reset to the Default Setting\n[b] Braille Notebook Pages PDF Settings Menu\n[m] Main Menu\n[q] Quit\n")
            choice = input(textwrapped_input_string + " ").strip().lower()

            if choice == "":
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("").
                continue
            elif choice == "m":
                #The function "back_to_main_menu_function()"
                #will set the Boolean flags "is_in_submenu" and 
                #"is_in_sub_submenu" to "False", which will break the submenu
                #"while" loops and return to the main menu.
                back_to_main_menu_function(json_settings_dictionary)
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("m").
                continue
            elif choice == "b":
                is_in_sub_submenu = False
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("b").
                continue
            elif choice == "r":
                #The "reset_to_default_setting()" function will reset the setting to its default value
                #found while accessing the value of the "json_default_settings_dictionary" dictionary 
                #with the key "setting_label_key". 
                #The "True" return value (if used) will break the submenu
                #loop and allow to return to the main menu or
                #the nested menu.
                json_settings_dictionary = reset_to_default_setting(json_settings_key, json_settings_dictionary, 
                    json_default_settings_dictionary, json_settings_file_path_name)
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("r").
                continue
            elif choice == "q":
                quit_function()
            user_input = int(choice)
            if user_input > 0:
                #The "set_numeric_setting()" function will set the value of the setting found while accessing
                #the "json_settings_dictionary" dictionary with the key "setting_label_key" to the provided
                #value ("setting_value"). 
                json_settings_dictionary = set_numeric_setting(user_input, json_settings_key, json_settings_dictionary, 
                json_settings_file_path_name)
            else:
                input("\nInvalid choice, press any key to continue.") 
        except ValueError:
            input("\nInvalid choice, press any key to continue.")
    return json_settings_dictionary


def set_braille_cell_line_color(json_settings_key, json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name):

    global is_in_sub_submenu
    is_in_sub_submenu = True

    while is_in_sub_submenu:
        try:
            #The "clear_screen()" function will clear the CLI screen
            #using the appropriate command depending on the operating system.
            clear_screen()

            print("=== Set the Braille Cell Line RGB or Hex Code Color ===\n\n")

            #The function "get_terminal_dimensions()" will return the number of columns 
            #and rows in the console, to allow to properly format the text and dividers.
            columns, lines = get_terminal_dimensions()

            print(f"Current Setting: {json_settings_dictionary[json_settings_key]} | Default: {json_default_settings_dictionary[json_settings_key]}.\n")

            textwrapped_instructions_string = textwrap.fill(braille_cell_line_color_rgb_tuple_string_comment_string, width=columns)
            textwrapped_input_string = textwrap.fill("Enter the color (RGB values or hex code), or select one of the above options:", width=columns)

            print(textwrapped_instructions_string + " ")
            print(f"\n[r] Reset to the Default Setting\n[b] Braille Notebook Pages PDF Settings Menu\n[m] Main Menu\n[q] Quit\n")
            choice = input(textwrapped_input_string + " ").strip().lower()

            if choice == "":
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("").
                continue
            elif choice == "m":
                #The function "back_to_main_menu_function()"
                #will set the Boolean flags "is_in_submenu" and 
                #"is_in_sub_submenu" to "False", which will break the submenu
                #"while" loops and return to the main menu.
                back_to_main_menu_function(json_settings_dictionary)
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("m").
                continue
            elif choice == "b":
                is_in_sub_submenu = False
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("b").
                continue
            elif choice == "r":
                #The "reset_to_default_setting()" function will reset the setting to its default value
                #found while accessing the value of the "json_default_settings_dictionary" dictionary 
                #with the key "setting_label_key". 
                #The "True" return value (if used) will break the submenu
                #loop and allow to return to the main menu or
                #the nested menu.
                json_settings_dictionary = reset_to_default_setting(json_settings_key, json_settings_dictionary, 
                    json_default_settings_dictionary, json_settings_file_path_name)
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("r").
                continue
            elif choice == "q":
                quit_function()
            user_input = choice.strip()

            #The function "get_rgb_tuple_from_string()" will extract the R, G and B 
            #channel values from a comma-separated string of digits and return the 
            #tuple of RGB values if all of these values were comprised within the 
            #bounds of 0-255, inclusively, or "False" otherwise. If there were 
            #no regex matches for such a sequence to begin with, "None" will be returned.
            rgb_tuple = get_rgb_tuple_from_string(user_input)
            if rgb_tuple:
                rgb_tuple_string = f"rgb{str(rgb_tuple)}"
                json_settings_dictionary[json_settings_key] = rgb_tuple_string
                #The function "atomic_save()" will create a temporary JSON file with the updated changes.
                #If the files is created successfully, then the files will be swapped. If a problem is 
                #encountered, the temp file will be unlinked and an error log will be reported.
                atomic_save(json_settings_dictionary, json_settings_file_path_name)
            #The function "get_rgb_tuple_from_string()" will extract the R, G and B 
            #channel values from a comma-separated string of digits and return the 
            #tuple of RGB values if all of these values were comprised within the 
            #bounds of 0-255, inclusively, or "False" otherwise. If there were 
            #no regex matches for such a sequence to begin with, "None" will be returned.
            elif rgb_tuple == None:
                #The function "hex_2_rgba_tuple()" extracts a 
                #color Hex code from a string argument and returns 
                #the corresponding RGBA tuple, where an A channel 
                #value of 255 (fully opaque) being included if there 
                #was no transparency information in the hex code string.
                rgba_tuple = hex_2_rgb_tuple(user_input)
                if rgba_tuple:
                    #The function "get_rgb_tuple_from_string()" will extract the R, G and B 
                    #channel values from a comma-separated string of digits and return the 
                    #tuple of RGB values if all of these values were comprised within the 
                    #bounds of 0-255, inclusively, or "False" otherwise. If there were 
                    #no regex matches for such a sequence to begin with, "None" will be returned.
                    
                    #Calling this function will check that the RGB channels are 
                    #in the bounds of 0-255.
                    rgb_tuple = get_rgb_tuple_from_string(str(rgba_tuple))
                    if rgb_tuple:
                        rgb_tuple_string = f"rgb{str(rgb_tuple)}"
                        #The value of the "Graph Line RGB or Hex Code Color"
                        #key of "json_settings_dictionary" is set to the value 
                        #of "rgb_tuple_string" and the changes are then saved.                    
                        json_settings_dictionary[json_settings_key] = rgb_tuple_string
                        #The function "atomic_save()" will create a temporary JSON file with the updated changes.
                        #If the files is created successfully, then the files will be swapped. If a problem is 
                        #encountered, the temp file will be unlinked and an error log will be reported.
                        atomic_save(json_settings_dictionary, json_settings_file_path_name)
                else:
                    input("\nInvalid choice, press any key to continue.")
            #If the return value from "get_rgb_tuple_from_string()" was "False",
            #Then it means that the user has provided a tuple with some values 
            #outside the 0-255 bounds.
            else:
                    input("\nInvalid choice, press any key to continue.")
        except ValueError:
            input("\nInvalid choice, press any key to continue.")
    return json_settings_dictionary


def set_page_numbers_font_color(json_settings_key, json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name):

    global is_in_sub_submenu
    is_in_sub_submenu = True

    while is_in_sub_submenu:
        try:
            #The "clear_screen()" function will clear the CLI screen
            #using the appropriate command depending on the operating system.
            clear_screen()

            print("=== Set the Page Numbers Font RGB or Hex Code Color ===\n\n")

            #The function "get_terminal_dimensions()" will return the number of columns 
            #and rows in the console, to allow to properly format the text and dividers.
            columns, lines = get_terminal_dimensions()

            print(f"Current Setting: {json_settings_dictionary[json_settings_key]} | Default: {json_default_settings_dictionary[json_settings_key]}.\n")

            textwrapped_instructions_string = textwrap.fill(page_numbers_text_color_rgb_tuple_string_comment_string, width=columns)
            textwrapped_input_string = textwrap.fill("Enter the color (RGB values or hex code), or select one of the above options:", width=columns)

            print(textwrapped_instructions_string + " ")
            print(f"\n[r] Reset to the Default Setting\n[b] Braille Notebook Pages PDF Settings Menu\n[m] Main Menu\n[q] Quit\n")
            choice = input(textwrapped_input_string + " ").strip().lower()

            if choice == "":
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("").
                continue
            elif choice == "m":
                #The function "back_to_main_menu_function()"
                #will set the Boolean flags "is_in_submenu" and 
                #"is_in_sub_submenu" to "False", which will break the submenu
                #"while" loops and return to the main menu.
                back_to_main_menu_function(json_settings_dictionary)
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("m").
                continue
            elif choice == "b":
                is_in_sub_submenu = False
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("b").
                continue
            elif choice == "r":
                #The "reset_to_default_setting()" function will reset the setting to its default value
                #found while accessing the value of the "json_default_settings_dictionary" dictionary 
                #with the key "setting_label_key". 
                #The "True" return value (if used) will break the submenu
                #loop and allow to return to the main menu or
                #the nested menu.
                json_settings_dictionary = reset_to_default_setting(json_settings_key, json_settings_dictionary, 
                    json_default_settings_dictionary, json_settings_file_path_name)
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("r").
                continue
            elif choice == "q":
                quit_function()
            user_input = choice.strip()

            #The function "get_rgb_tuple_from_string()" will extract the R, G and B 
            #channel values from a comma-separated string of digits and return the 
            #tuple of RGB values if all of these values were comprised within the 
            #bounds of 0-255, inclusively, or "False" otherwise. If there were 
            #no regex matches for such a sequence to begin with, "None" will be returned.
            rgb_tuple = get_rgb_tuple_from_string(user_input)
            if rgb_tuple:
                rgb_tuple_string = f"rgb{str(rgb_tuple)}"
                json_settings_dictionary[json_settings_key] = rgb_tuple_string
                #The function "atomic_save()" will create a temporary JSON file with the updated changes.
                #If the files is created successfully, then the files will be swapped. If a problem is 
                #encountered, the temp file will be unlinked and an error log will be reported.
                atomic_save(json_settings_dictionary, json_settings_file_path_name)
            #The function "get_rgb_tuple_from_string()" will extract the R, G and B 
            #channel values from a comma-separated string of digits and return the 
            #tuple of RGB values if all of these values were comprised within the 
            #bounds of 0-255, inclusively, or "False" otherwise. If there were 
            #no regex matches for such a sequence to begin with, "None" will be returned.
            elif rgb_tuple == None:
                #The function "hex_2_rgba_tuple()" extracts a 
                #color Hex code from a string argument and returns 
                #the corresponding RGBA tuple, where an A channel 
                #value of 255 (fully opaque) being included if there 
                #was no transparency information in the hex code string.
                rgba_tuple = hex_2_rgb_tuple(user_input)
                if rgba_tuple:
                    #The function "get_rgb_tuple_from_string()" will extract the R, G and B 
                    #channel values from a comma-separated string of digits and return the 
                    #tuple of RGB values if all of these values were comprised within the 
                    #bounds of 0-255, inclusively, or "False" otherwise. If there were 
                    #no regex matches for such a sequence to begin with, "None" will be returned.
                    
                    #Calling this function will check that the RGB channels are 
                    #in the bounds of 0-255.
                    rgb_tuple = get_rgb_tuple_from_string(str(rgba_tuple))
                    if rgb_tuple:
                        rgb_tuple_string = f"rgb{str(rgb_tuple)}"
                        #The value of the "Graph Line RGB or Hex Code Color"
                        #key of "json_settings_dictionary" is set to the value 
                        #of "rgb_tuple_string" and the changes are then saved.                    
                        json_settings_dictionary[json_settings_key] = rgb_tuple_string
                        #The function "atomic_save()" will create a temporary JSON file with the updated changes.
                        #If the files is created successfully, then the files will be swapped. If a problem is 
                        #encountered, the temp file will be unlinked and an error log will be reported.
                        atomic_save(json_settings_dictionary, json_settings_file_path_name)
                else:
                    input("\nInvalid choice, press any key to continue.")
            #If the return value from "get_rgb_tuple_from_string()" was "False",
            #Then it means that the user has provided a tuple with some values 
            #outside the 0-255 bounds.
            else:
                    input("\nInvalid choice, press any key to continue.")
        except ValueError:
            input("\nInvalid choice, press any key to continue.")
    return json_settings_dictionary
    
  
def set_page_number_font_size(json_settings_key, json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name):

    global is_in_sub_submenu
    is_in_sub_submenu = True

    while is_in_sub_submenu:
        try:
            #The "clear_screen()" function will clear the CLI screen
            #using the appropriate command depending on the operating system.
            clear_screen()

            print("=== Set the Page Numbers Font Size ===\n\n")

            #The function "get_terminal_dimensions()" will return the number of columns 
            #and rows in the console, to allow to properly format the text and dividers.
            columns, lines = get_terminal_dimensions()

            print(f"Current Setting: {json_settings_dictionary[json_settings_key]} | Default: {json_default_settings_dictionary[json_settings_key]}.\n")

            textwrapped_instructions_string = textwrap.fill(page_numbers_font_size_comment_string, width=columns)
            textwrapped_input_string = textwrap.fill("Enter the page numbers font size (integer above zero), or select one of the above options:", width=columns)

            print(textwrapped_instructions_string + " ")
            print(f"\n[r] Reset to the Default Setting\n[b] Braille Notebook Pages PDF Settings Menu\n[m] Main Menu\n[q] Quit\n")
            choice = input(textwrapped_input_string + " ").strip().lower()

            if choice == "":
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("").
                continue
            elif choice == "m":
                #The function "back_to_main_menu_function()"
                #will set the Boolean flags "is_in_submenu" and 
                #"is_in_sub_submenu" to "False", which will break the submenu
                #"while" loops and return to the main menu.
                back_to_main_menu_function(json_settings_dictionary)
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("m").
                continue
            elif choice == "b":
                is_in_sub_submenu = False
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("b").
                continue
            elif choice == "r":
                #The "reset_to_default_setting()" function will reset the setting to its default value
                #found while accessing the value of the "json_default_settings_dictionary" dictionary 
                #with the key "setting_label_key". 
                #The "True" return value (if used) will break the submenu
                #loop and allow to return to the main menu or
                #the nested menu.
                json_settings_dictionary = reset_to_default_setting(json_settings_key, json_settings_dictionary, 
                    json_default_settings_dictionary, json_settings_file_path_name)
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("r").
                continue
            elif choice == "q":
                quit_function()
            user_input = int(choice)
            if user_input > 0:
                #The "set_numeric_setting()" function will set the value of the setting found while accessing
                #the "json_settings_dictionary" dictionary with the key "setting_label_key" to the provided
                #value ("setting_value"). 
                json_settings_dictionary = set_numeric_setting(user_input, json_settings_key, json_settings_dictionary, 
                json_settings_file_path_name)
            else:
                input("\nInvalid choice, press any key to continue.") 
        except ValueError:
            input("\nInvalid choice, press any key to continue.")
    return json_settings_dictionary 
  
  
def set_pdf_document_jpeg_image_quality_percentage(json_settings_key, json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name):

    global is_in_sub_submenu
    is_in_sub_submenu = True

    while is_in_sub_submenu:
        try:
            #The "clear_screen()" function will clear the CLI screen
            #using the appropriate command depending on the operating system.
            clear_screen()

            print("=== Set the PDF Document JPEG Image Quality Percentage ===\n\n")

            #The function "get_terminal_dimensions()" will return the number of columns 
            #and rows in the console, to allow to properly format the text and dividers.
            columns, lines = get_terminal_dimensions()

            print(f"Current Setting: {json_settings_dictionary[json_settings_key]} | Default: {json_default_settings_dictionary[json_settings_key]}.\n")

            textwrapped_instructions_string = textwrap.fill(pdf_quality_percentage_comment_string, width=columns)
            textwrapped_input_string = textwrap.fill("Enter the quality percentage (integer between 1 and 100), or select one of the above options:", width=columns)

            print(textwrapped_instructions_string + " ")
            print(f"\n[r] Reset to the Default Setting\n[b] Braille Notebook Pages PDF Settings Menu\n[m] Main Menu\n[q] Quit\n")
            choice = input(textwrapped_input_string + " ").strip().lower()

            if choice == "":
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("").
                continue
            elif choice == "m":
                #The function "back_to_main_menu_function()"
                #will set the Boolean flags "is_in_submenu" and 
                #"is_in_sub_submenu" to "False", which will break the submenu
                #"while" loops and return to the main menu.
                back_to_main_menu_function(json_settings_dictionary)
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("m").
                continue
            elif choice == "b":
                is_in_sub_submenu = False
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("b").
                continue
            elif choice == "r":
                #The "reset_to_default_setting()" function will reset the setting to its default value
                #found while accessing the value of the "json_default_settings_dictionary" dictionary 
                #with the key "setting_label_key". 
                #The "True" return value (if used) will break the submenu
                #loop and allow to return to the main menu or
                #the nested menu.
                json_settings_dictionary = reset_to_default_setting(json_settings_key, json_settings_dictionary, 
                    json_default_settings_dictionary, json_settings_file_path_name)
                #A continue needs to be used, as we don't want 
                #the code below the "elif" statements to run,
                #which would cause a ValueError on int("r").
                continue
            elif choice == "q":
                quit_function()
            user_input = int(choice)
            if user_input > 0 and user_input <= 100:
                #The "set_numeric_setting()" function will set the value of the setting found while accessing
                #the "json_settings_dictionary" dictionary with the key "setting_label_key" to the provided
                #value ("setting_value"). 
                json_settings_dictionary = set_numeric_setting(user_input, json_settings_key, json_settings_dictionary, 
                json_settings_file_path_name)
            else:
                input("\nInvalid choice, press any key to continue.") 
        except ValueError:
            input("\nInvalid choice, press any key to continue.")
    return json_settings_dictionary  
    

#The "braille_notebook_pages_PDF_settings_menu()" function will run a "while is_in_submenu"
#loop that will allow the user to navigate the menu, and the loop will 
#be broken out of when they select the "Quit" option.
def braille_notebook_pages_PDF_settings_menu(json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name):

    global is_in_submenu
    is_in_submenu = True

    while is_in_submenu:
        #The "clear_screen()" function will clear the CLI screen
        #using the appropriate command depending on the operating system.
        clear_screen()

        #The function "get_terminal_dimensions()" will return the number of columns 
        #and rows in the console, to allow to properly format the text and dividers.
        columns, lines = get_terminal_dimensions()

        textwrapped_toggle_string_page_numbers_mode = textwrap.fill(do_write_page_numbers_comment_string, width=columns)

        if (json_settings_dictionary["Print Page Numbers Mode"]):
            page_numbers_mode_state = "ON"
        else:
            page_numbers_mode_state = "OFF"
            
        textwrapped_toggle_string_duplex_mode = textwrap.fill(generate_notebook_pages_in_duplex_mode_comment_string, width=columns)

        if (json_settings_dictionary["Generate Notebook Pages in Duplex Mode"]):
            duplex_mode_state = "ON"
        else:
            duplex_mode_state = "OFF"

        braille_notebook_pages_PDF_settings_menu_actions_dict = {
        "1": [f"Total Number of Notebook Pages to Generate ({json_settings_dictionary["Total Number of Notebook Pages to Generate"]})", set_total_number_of_notebook_pages_to_generate, ("Total Number of Notebook Pages to Generate", json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name)],
        "2": [f"Notebook Starting Page Number ({json_settings_dictionary["Notebook Starting Page Number"]})", set_notebook_starting_page_number, ("Notebook Starting Page Number", json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name)],
        "3": [f"A4 or US Letter Format Selection ({json_settings_dictionary["A4 or US Letter Format Selection"]})", set_a4_or_us_letter_format, ("A4 or US Letter Format Selection", json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name)],
        "4": [f"Braille Cell Line Pixel Width ({json_settings_dictionary["Braille Cell Line Pixel Width"]})", set_braille_cell_line_pixel_width, ("Braille Cell Line Pixel Width", json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name)], 
        "5": [f"Braille Cell Line Color ({json_settings_dictionary["Braille Cell Line RGB or Hex Code Color"]})", set_braille_cell_line_color, ("Braille Cell Line RGB or Hex Code Color", json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name)],
        "6": [f"Page Numbers Font Color ({json_settings_dictionary["Page Numbers Font RGB or Hex Code Color"]})", set_page_numbers_font_color, ("Page Numbers Font RGB or Hex Code Color", json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name)],
        "7": [f"Page Numbers Font Size ({json_settings_dictionary["Page Numbers Font Size"]})", set_page_number_font_size, ("Page Numbers Font Size", json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name)],
        "8": [f"PDF Document JPEG Image Quality Percentage ({json_settings_dictionary["PDF Document JPEG Image Quality Percentage"]})", set_pdf_document_jpeg_image_quality_percentage, ("PDF Document JPEG Image Quality Percentage", json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name)],
        "p": ["Toggle Print Page Numbers Mode On/Off", toggle_boolean_setting, ("Print Page Numbers Mode", json_settings_dictionary, json_settings_file_path_name)],
        "d": ["Toggle Generate Notebook Pages in Duplex Mode On/Off", toggle_boolean_setting, ("Generate Notebook Pages in Duplex Mode", json_settings_dictionary, json_settings_file_path_name)],
        "m": ["Main Menu", back_to_main_menu_function, (json_settings_dictionary,)],
        "q": ["Quit", quit_function, ()]}

        #The function "textwrap_action_strings_in_menu_action_dict()", which takes in 
        #a menu action dictionary comprised of one character keys and values made up
        #of a three-member tuple (action string, function, function arguments).
        #The action strings ("value[0]") will be textwrapped and the modified
        #dictionary will be returned.
        braille_notebook_pages_PDF_settings_menu_actions_dict = textwrap_action_strings_in_menu_action_dict(braille_notebook_pages_PDF_settings_menu_actions_dict)

        print("=== Braille Notebook Pages PDF Settings Menu ===\n\n")

        #The function "get_terminal_dimensions()" will return the number of columns 
        #and rows in the console, to allow to properly format the text and dividers.
        columns, lines = get_terminal_dimensions()

        print(f"Print page numbers mode is currently turned {page_numbers_mode_state}{" (Default value)" * (json_settings_dictionary["Print Page Numbers Mode"])}.\n")

        print(textwrapped_toggle_string_page_numbers_mode + "\n")
        
        print(f"Generate notebook pages in duplex mode is currently turned {duplex_mode_state}{" (Default value)" * (json_settings_dictionary["Generate Notebook Pages in Duplex Mode"])}.\n")

        print(textwrapped_toggle_string_duplex_mode + "\n")

        print(textwrap.fill("This menu will allow you to specify the settings for the layout of your Braille notebook pages. Further details are available in the submenu options, or in the 'README.txt' file.", width=columns) + "\n")

        #The function "run_menu" will retrieve and call the function
        #at the appropriate choice key in the "menu_actions_dict"
        json_settings_dictionary = run_menu(braille_notebook_pages_PDF_settings_menu_actions_dict, json_settings_dictionary)
    return json_settings_dictionary 
    

#The "reset_all_settings()" function will set the value "json_settings_dictionary"
#to that of "json_default_settings_dictionary" and save the changes to the JSON file.
def reset_all_settings(json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name):

    global is_in_submenu
    is_in_submenu = True

    while is_in_submenu:

        #The "clear_screen()" function will clear the CLI screen
        #using the appropriate command depending on the operating system.
        clear_screen()

        print("=== Reset All Settings ===\n\n")

        #The function "get_terminal_dimensions()" will return the number of columns 
        #and rows in the console, to allow to properly format the text and dividers.
        columns, lines = get_terminal_dimensions()
        textwrapped_input_string = textwrap.fill("Are you sure you want to reset all of the settings? Enter (y/n), or select one of the above options: ", width=columns)

        print(f"[m] Main Menu\n[q] Quit\n")

        choice = input(textwrapped_input_string + " ").strip().lower()
        if choice in ["", "n"]:
            #A continue needs to be used, as we don't want 
            #the code below the "elif" statements to run,
            #which would cause a ValueError on int("").
            continue
        elif choice == "m":
            #The function "back_to_main_menu_function()"
            #will set the Boolean flags "is_in_submenu" and 
            #"is_in_sub_submenu" to "False", which will break the submenu
            #"while" loops and return to the main menu.
            return json_settings_dictionary
        elif choice == "q":
            quit_function()
        elif choice == "y":           
            #A deep copy (since it contains a list of deleted pages) of 
            #"json_default_settings_dictionary" is made so as to avoid having
            #both "json_settings_dictionary" and "json_default_settings_dictionary"
            #pointing to the same address.
            json_settings_dictionary = deepcopy(json_default_settings_dictionary)
            #The function "atomic_save()" will create a temporary JSON file with the updated changes.
            #If the files is created successfully, then the files will be swapped. If a problem is 
            #encountered, the temp file will be unlinked and an error log will be reported.
            atomic_save(json_settings_dictionary, json_settings_file_path_name)
            print("\nAll settings have successfully been reset to their default values.")
            input("\nPress any key continue.")
        else:
            input("\nInvalid choice, press any key to continue.")
    return json_settings_dictionary   

#The "main_menu()" function will run a "while True"
#loop that will allow the user to navigate the menu, and the
#loop will be broken out of when they select the "Quit" option,
#or when they press Ctrl+C (SIGINT, Signal Interrupt).
def main_menu(json_settings_dictionary, json_default_settings_dictionary, cwd, json_settings_file_path_name):

    while True:
        #The "clear_screen()" function will clear the CLI screen
        #using the appropriate command depending on the operating system.
        clear_screen()

        menu_actions_dict = {
        "1": ["Perform OCR on Scans with Current Settings", perform_ocr_on_scans, (json_settings_dictionary, json_default_settings_dictionary)],
        "2": ["Generate Braille Notebook Pages PDF With Current Settings", generate_grid_pdf, (json_settings_dictionary, json_default_settings_dictionary)],
        "3": ["Scan Processing Settings Menu (Settings that help the code locate the squares and detect the colors)", scan_processing_settings_menu, (json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name)],
        "4": ["Braille Notebook Pages PDF Settings Menu", braille_notebook_pages_PDF_settings_menu, (json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name)],
        "r": ["Reset Defaults", reset_all_settings, (json_settings_dictionary, json_default_settings_dictionary, json_settings_file_path_name)],
        "q": ["Quit", quit_function, ()]}

        #The function "textwrap_action_strings_in_menu_action_dict()", which takes in 
        #a menu action dictionary comprised of one character keys and values made up
        #of a three-member tuple (action string, function, function arguments).
        #The action strings ("value[0]") will be textwrapped and the modified
        #dictionary will be returned.
        menu_actions_dict = textwrap_action_strings_in_menu_action_dict(menu_actions_dict)

        print("  BrailleReader")
        print("=== Main Menu ===\n\n")

        #The function "run_menu" will retrieve and call the function
        #at the appropriate choice key in the "menu_actions_dict"
        json_settings_dictionary = run_menu(menu_actions_dict, json_settings_dictionary)

#The "load_json_file()" function will create a JSON file if 
#one isn't already there or of it is not properly formed.
def load_json_file(json_file_path_name, json_default_dictionary):
    need_to_generate_new_json_file = False
    if os.path.isfile(json_file_path_name):
        #A try-except statement is used in case
        #the JSON file is malformed or empty,
        #in which case the Boolean variable
        #"need_to_generate_new_json_file" will
        #be set to "True" and the "if" statement
        #below this one would run.
        try:
            #The "utf-8-sig" encoding handles files with or without a BOM automatically
            with open(json_file_path_name, "r", encoding="utf-8-sig") as f:
                json_dictionary = json.load(f)
        except json.JSONDecodeError:
            need_to_generate_new_json_file = True
    else:
        need_to_generate_new_json_file = True

    if need_to_generate_new_json_file:
        
        #A deep copy (since it contains a list of deleted pages) of 
        #"json_default_dictionary" is made so as to avoid having
        #both "json_dictionary" and "json_default_dictionary"
        #pointing to the same address.
        json_dictionary = deepcopy(json_default_dictionary)

        #Create a low-level file descriptor (used for atomic saves)
        #The two access flags "os.O_RDWR" and "os.O_CREAT" allow for the file to be 
        #read and written to and created if it doesn't already exist, respectively.
        file_descriptor = os.open(json_file_path_name, os.O_RDWR | os.O_CREAT)
        with os.fdopen(file_descriptor, "w+", encoding="utf-8") as f:
            #Write the default values found in "json_settings_dictionary" in the empty JSON file, 
            #with four space indentations to make it more human-readable.
            #The "ensure_ascii" argument needs to be set to "False" to 
            #avoid having the accented characters (diacritics) escaped.
            json.dump(json_dictionary, f, indent=4, ensure_ascii=False)
            #Ensure the data is flushed to hardware.
            f.flush()
            #"os.fsync(f.fileno())" is required to force the OS to physically commit
            #every bit of information to the hardware storage right now, preventing 
            #a situation where an empty file might be created if the computer crashed
            #before the OS finished waiting before committing the file to memory. 
            os.fsync(f.fileno())
            
    return json_dictionary    

#The function "create_default_json_files()" will load the JSON data from file
#and store them in the "json_settings_dictionary", or initialize the
#dictionary based on the values of "json_default_settings_dictionary".
#The same will be done for the language JSON dictionary.
def create_default_json_files(json_settings_file_path_name): 

    json_default_settings_dictionary = {
        #SCAN PROCESSING SETTINGS
        "_comment_1" : dpi_setting_comment_string,
        "Scan Resolution in DPI" : 200,

        "_comment_2" : number_of_standard_deviations_for_detecting_dots_comment_string,
        "Braille Dot Detection Multiplier" : 20.0,

        "_comment_3" : brightness_level_comment_string,
        "Brightness Level" : 20,

        "_comment_4" : contrast_level_comment_string,
        "Contrast Level" : 1.0,

        "_comment_5" : paper_color_filter_threshold_comment_string,
        "Paper Color Filter Threshold" : 255,
        
        "_comment_6" : ocr_output_file_format_comment_string,
        "OCR Output File Format" : "RTF",
        
        "_comment_7" : auto_collate_mode_comment_string,
        "Auto Collate Mode" : False,
        
        "_comment_8" : current_braille_mode_comment_string,
        "Current Braille Mode" : grade_I_braille_mode_string,
        
        #BLANK BRAILLE CELL PDF DOCUMENT SETTINGS
        "_comment_9" : current_US_Letter_or_A4_format_string_comment_string,
        "A4 or US Letter Format Selection": "US Letter",

        "_comment_10" : braille_cell_line_pixel_width_comment_string,
        "Braille Cell Line Pixel Width" : 3,

        "_comment_11" : braille_cell_line_color_rgb_tuple_string_comment_string,
        "Braille Cell Line RGB or Hex Code Color" : "rgb(225, 225, 225)",

        "_comment_12" : do_write_page_numbers_comment_string,
        "Print Page Numbers Mode" : True,

        "_comment_13" : page_numbers_text_color_rgb_tuple_string_comment_string,
         "Page Numbers Font RGB or Hex Code Color" : "rgb(125, 125, 125)",

        "_comment_14" : page_numbers_font_size_comment_string,
         "Page Numbers Font Size" : 60,

        "_comment_15" : number_of_pages_comment_string,
        "Total Number of Notebook Pages to Generate" : 100,
        
        "_comment_16" : starting_page_number_comment_string,
        "Notebook Starting Page Number" : 1,
        
        "_comment_17" : generate_notebook_pages_in_duplex_mode_comment_string,
        "Generate Notebook Pages in Duplex Mode": True,
        
        "_comment_18" : pdf_quality_percentage_comment_string,
        "PDF Document JPEG Image Quality Percentage": 75,
    }

    #The "load_json_file()" function will create a JSON file if 
    #one isn't already there or of it is not properly formed.
    json_settings_dictionary = load_json_file(json_settings_file_path_name, json_default_settings_dictionary)

    return json_default_settings_dictionary, json_settings_dictionary
   
#The "main()" function will initialize the path variables and the "json_settings_dictionary" and 
#"json_default_settings_dictionary" dictionaries by calling the "create_default_json_files()" function.
#It will then initiate the main menu loop by calling the "main_menu()" function.
def main():
    #Register the Signal Interrupt (SIGINT) handler that will
    #call the "signal_interrupt_signal_handler()" function 
    #when the user presses on CTRL + C to exit the app.

    #The function "signal_interrupt_signal_handler()" will call
    #"sys.exit(0)" to exit the program normally.
    signal.signal(signal.SIGINT, signal_interrupt_signal_handler)

    cwd = os.getcwd()

    json_settings_file_path_name = os.path.join(cwd, "settings.json")

    #The function "create_default_json_files()" will load the JSON data from file
    #and store them in the "json_settings_dictionary", or initialize the
    #dictionary based on the values of "json_default_settings_dictionary".
    #The same will be done for the language JSON dictionary.
    json_default_settings_dictionary, json_settings_dictionary = create_default_json_files(json_settings_file_path_name)

    #The function "get_user_settings()" will retrieve the current settings from the 
    #"json_settings_dictionary" and store them into some variables that will be returned.
    #If any of these values are invalid, the default setting found in the dictionary 
    #"json_default_settings_dictionary" will be used instead.
    
    for braille_mode in [grade_I_braille_mode_string, extended_grade_I_braille_mode_string, coding_braille_mode_string]:
        #The function "get_braille_json_data()" will create a Braille JSON
        #file corresponding to the current Braille mode if it is absent from 
        #the root folder, and open it to retrieve the Braille JSON dictionary 
        #and language string that is the key to the nested JSON dictionary 
        #containing the formatting and Braille character list data.
        braille_json_dictionary, _ = get_braille_json_data(braille_mode)

    #The "main_menu()" function will run a "while True"
    #loop that will allow the user to navigate the menu, and the
    #loop will be broken out of when they select the "Quit" option,
    #or when they press Ctrl+C (SIGINT, Signal Interrupt).
    main_menu(json_settings_dictionary, json_default_settings_dictionary, cwd, json_settings_file_path_name)


if __name__ == '__main__':

    try:
        

        
        #=================================================================================== 
        #GLOBAL VARIABLES 
        #===================================================================================
        press_any_key_string = "\nPress any key to continue.\n"
        cwd = os.getcwd()
        scans_folder_name = "Scans"
        scans_folder_path = os.path.join(cwd, scans_folder_name)
        ocr_results_folder_name = "OCR Results"
        ocr_results_folder_path = os.path.join(cwd, ocr_results_folder_name)
        blank_grid_folder_name = "Blank Braille Cell Grid Scan"
        blank_grid_folder_path = os.path.join(scans_folder_path, blank_grid_folder_name)
        page_numbers_font_folder_name = "Page Numbers Font TTF file"
        page_numbers_font_path = os.path.join(page_numbers_font_folder_name)
       
        black_square_side_dimension_in_template = 50
        quarter_inch_margin_pixels_at_300_dpi = 75
        one_inch_in_pixels_at_300_dpi = 300
        gutter_margin_pixels_at_300_dpi = 225
        excluded_border_pixels = 25 
        braille_cell_inner_square_dimension = 25
        braille_cell_width = braille_cell_inner_square_dimension * 2
        braille_cell_height = braille_cell_inner_square_dimension * 3
        horizontal_spacer_between_braille_cells = 12
        vertical_spacer_between_braille_cells = 25
        
        empty_braille_cell_placeholder_string = "empty Braille cell"
        
        #Every subcell of every Braille cell of every row will be screened 
        #to see if that subcell's grayscale value falls below the threshold 
        #for Braille dot detection. As the subcell grayscale values were 
        #added in the same order in which Braille dots are labeled (1, 2, 3 
        #in the left column and then 4, 5, and 6 in the right column) then 
        #the Braille character may be designated by a string of Braille 
        #dots corresponding to the subcell index plus one (as the "j" 
        #index is zero-indexed). The "braille_cell_dot_string" string
        #will be used to get the actual Braille character corresponding 
        #to that Braille cell by accessing the dictionary of Braille cell 
        #dot strings  keys to unicode Braille character values 
        #"dictionary_of_braille_cell_dot_string_keys_to_braille_character_values_for_all_64_characters".
        dictionary_of_braille_cell_dot_string_keys_to_braille_character_values_for_all_64_characters = {
            "1":"⠁", "12":"⠃", "14":"⠉", "145":"⠙", "15":"⠑", "124":"⠋", "1245":"⠛", "125":"⠓", "24":"⠊", "245":"⠚", 
            "13":"⠅", "123":"⠇", "134":"⠍", "1345":"⠝", "135":"⠕", "1234":"⠏", "12345":"⠟", "1235":"⠗", "234":"⠎", "2345":"⠞", 
            "136":"⠥", "1236":"⠧", "1346":"⠭", "13456":"⠽", "1356":"⠵", "12346":"⠯", "123456":"⠿", "12356":"⠷", "2346":"⠮", "23456":"⠾",
            "16":"⠡", "126":"⠣", "146":"⠩", "1456":"⠹", "156":"⠱", "1246":"⠫", "12456":"⠻", "1256":"⠳", "246":"⠪", "2456":"⠺",
            "2":"⠂", "23":"⠆", "25":"⠒", "256":"⠲", "26":"⠢", "235":"⠖", "2356":"⠶", "236":"⠦", "35":"⠔", "356":"⠴",
            "34":"⠌", "346":"⠬", "3456":"⠼", "345":"⠜", "3":"⠄", "36":"⠤",
            "4":"⠈", "45":"⠘", "456":"⠸", "5":"⠐", "46":"⠨", "56":"⠰", "6":"⠠", empty_braille_cell_placeholder_string:"⠀"            
        }
        
        dictionary_of_braille_character_keys_to_braille_cell_dot_string_values_for_all_64_characters = {
            "⠁":"1", "⠃":"12", "⠉":"14", "⠙":"145", "⠑":"15", "⠋":"124", "⠛":"1245", "⠓":"125", "⠊":"24", "⠚":"245", 
            "⠅":"13", "⠇":"123", "⠍":"134", "⠝":"1345", "⠕":"135", "⠏":"1234", "⠟":"12345", "⠗":"1235", "⠎":"234", "⠞":"2345", 
            "⠥":"136", "⠧":"1236", "⠭":"1346", "⠽":"13456", "⠵":"1356", "⠯":"12346", "⠿":"123456", "⠷":"12356", "⠮":"2346", "⠾":"23456",
            "⠡":"16", "⠣":"126", "⠩":"146", "⠹":"1456", "⠱":"156", "⠫":"1246", "⠻":"12456", "⠳":"1256", "⠪":"246", "⠺":"2456",
            "⠂":"2", "⠆":"23", "⠒":"25", "⠲":"256", "⠢":"26", "⠖":"235", "⠶":"2356", "⠦":"236", "⠔":"35", "⠴":"356",
            "⠌":"34", "⠬":"346", "⠼":"3456", "⠜":"345", "⠄":"3", "⠤":"36",
            "⠈":"4", "⠘":"45", "⠸":"456", "⠐":"5", "⠨":"46", "⠰":"56", "⠠":"6", "⠀":empty_braille_cell_placeholder_string            
        }
        
        #The following three final-letter groupsigns map to printed English suffixes (less, ness, sion)
        #that can also form whole words. These Braille groupsigns therefore cannot be used to
        #designate a whole word, in order to avoid such ambiguities as " ⠰⠎ " meaning "grade 1 's'".
        #Substitutions are thus made only if the matches are preceded by a Braille character that maps
        #to a letter or to letters. Because of this ambiguity, the transcription of the final-letter
        #groupsign "ness" needs to be done before dealing with the Grade I. Handling the final-letter
        #groupsigns "less" and "sion" before dealing with Grade I shouldn't pose a problem,
        #as the first character of both these groupsigns ("⠨") isn't a letter and therefore wouldn't
        #be found in a Group I passage.
        braille_alphabet = ["⠁", "⠃", "⠉", "⠙", "⠑", "⠋", "⠛", "⠓", "⠊", "⠚", "⠅", "⠇", "⠍", "⠝",
        "⠕", "⠏", "⠟", "⠗", "⠎", "⠞", "⠥", "⠧", "⠺", "⠭", "⠽", "⠵", "a", "b", "c", "d", "e", "f",
        "g", "h", "i", "j", "k", "l", "m", "n", "o", "p", "q", "r", "s", "t", "u", "v", "w", "x", "y", "z"]
        contraction_characters = ["⠡", "⠩", "⠹", "⠱", "⠳", "⠌", "⠣", "⠫", "⠻", "⠪", "⠜", "⠬",
        "⠲", "⠢", "⠔", "⠯", "⠿", "⠷", "⠮", "⠾"]

        #The "default_braille_json_dictionary" variable will hold the 
        #nested dictionary of default grade I English Braille data.

        #Here is a description of the JSON keys with their default values being parenthesized.
        #You may modify the JSON files, however the code relies on the JSON dictionary key labels 
        #(e.g., "Line Break RTF Command in Braille") to extract the Braille string values corresponding 
        #to these keys. You must then only modify the values (e.g., "⠸⠡⠇⠔⠑['⠀']?" for the 
        #"Line Break RTF Command in Braille" JSON key mentioned above), while making sure that 
        #any new values are not found within other values of the JSON dictionary, with the exception 
        #of opening and closing character formatting RTF commands (more on that below). The reason 
        #for this is that the code changes the Braille RTF commands sequentially and you do not want 
        #one of these substitutions to happen in the middle of a different RTF command. For example, 
        #"⠸⠡⠃" ("\b") could also be found within a hypothetical RTF command "⠸⠡⠃⠕⠇⠙" ("\bold") 
        #that you would have included in the Braille JSON file for illustration purposes only, 
        #which would lead to "\b⠕⠇⠙" if the former were processed before the latter.
        
        #=========================================================================================================
        # AUTOMATIC TYPO REMOVAL
        #=========================================================================================================
        #"Typos Braille Designator" ("⠿⠿"): The sequence of Braille characters that will automatically be removed by the code.
        #Should you write Braille in ink, you could simply fill the typo with dots and include another full cell after it.
        
        #=========================================================================================================
        # NUMERIC CHARACTERS
        #=========================================================================================================
        #Any consecutive sequence of Braille characters between a-j and decimal points ("." in English), 
        #thousandths separators ("," in English) or numeric fraction lines ("/"), of which sequence is 
        #preceded by a numeric mode indicator Braille character ("⠼") will be transcribed in numeric format.
        #For example, "⠼⠁⠃⠉⠂⠙⠑⠋⠲⠛⠓" would be transcribed to "123,456.78", and "⠼⠁⠌⠃" would be transcribed to "1/2".
        
        #"Numeric Fraction Line" ("⠌", "/")
        #"Decimal Point Character" ("⠲", ".")
        #"Thousandths Separator Character" ("⠂", ",")
        
        #=========================================================================================================
        # UPPERCASE CHARACTERS (ALL LANGUAGES), UPPERCASE WORDS AND PASSAGES (ONLY IN UNIFIED ENGLISH BRAILLE (UEB))
        #=========================================================================================================
        #"Uppercase Prefix" ("⠠"): The uppercase prefix that may be used before a Braille letter in order to capitalize it, 
        #or before a word ("⠠⠠") to capitalize the entire word (or up to the capitalization terminator symbol ("⠠⠄"), 
        #or before a passage ("⠠⠠⠠") to capitalize every letter up to the capitalization terminator symbol.
        #The uppercase typeform indicators are mapped to the character style number 5 
        #in the RTF prolog ("{\*\cs5\additive\f0\caps \sbasedon3 Caps Character Style;}" by default).
        
        #Should you be using a Braille version other than Unified English Braille (UEB), you could possibly need 
        #to change the value of the key "Uppercase Prefix" in the Braille JSON dictionaries.
        
        #=========================================================================================================
        # RTF CHARACTER FORMATTING COMMANDS IN BRAILLE (ALL LANGUAGES)
        #=========================================================================================================
        #The italics, bold, underline, caps and small caps opening and closing RTF commands 
        #give you another option to format your text. These work in any language, provided 
        #that you set the corresponding JSON dictionary values to unambiguous search queries,
        #and that the closing RTF commands end with the numeral zero ("⠼⠚") before any optional 
        #spaces (['⠀']?).
        
        #Italics Opening RTF Command: "\i", default Braille value of r"⠸⠡⠊['⠀']?", 
        #where ['⠀']? means the presence of zero or one empty Braille cell 
        #(**it should be noted that the '⠀' character is an empty Braille cell and not a space!**) 
        #Italics Closing RTF Command: "\i0", default Braille value of r"⠸⠡⠊⠼⠚['⠀']?"
        
        #Bold Opening RTF Command: "\b", default Braille value of r"⠸⠡⠃['⠀']?"
        #Bold Closing RTF Command: "\b0", default Braille value of r"⠸⠡⠃⠼⠚['⠀']?"
        
        #Underline Opening RTF Command: "\ul", default Braille value of r"⠸⠡⠥⠇['⠀']?"
        #Underline Closing RTF Command: "\ul0", default Braille value of r"⠸⠡⠥⠇⠼⠚['⠀']?"
        
        #Caps Opening RTF Command: "\caps", default Braille value of r"⠸⠡⠉⠁⠏⠎['⠀']?"
        #Caps Closing RTF Command: "\caps0", default Braille value of r"⠸⠡⠉⠁⠏⠎⠼⠚['⠀']?"
        
        #Small caps Opening RTF Command: "\scaps", default Braille value of r"⠸⠡⠎⠉⠁⠏⠎['⠀']?"
        #Small caps Closing RTF Command: "\scaps0", default Braille value of r"⠸⠡⠎⠉⠁⠏⠎⠼⠚['⠀']?"  
        
        #=========================================================================================================
        # A NOTE ON OPTIONAL SPACES FOLLOWING RTF COMMANDS
        #=========================================================================================================
        #RTF commands such as "\b " include an optional space after them, which does not show up 
        #in the rendered RTF document when opened in a word processor. Therefore, should you want 
        #to include a space in your text after an RTF command, it will be important to include **two**
        #spaces after it. For example, the string that was transcribed from Braille: "Some\b  Bold\b0 text"
        #would give the following result when rendered, where bold text is flanked by two asterisks
        #in this text file: "Some **Bold**text". Notice the missing space between "**Bold**" and "text" 
        #because only one space was included in the original text.
        
        #Of note, any text following a backslash "\" in the transcribed text that is not recognized as 
        #a valid RTF command will typically not be displayed in a word processor, although it will still 
        #be visible when opening the RTF file in a simple text editor like Notepad.
        
        #Also, there are no optional spaces after RTF escapes. If you were to manually escape a special character,
        #any spaces included after the RTF escapes would make their way into the final document (e.g., "\'a9 2027" 
        #would be displayed as "© 2027" in your word processor).
        
        #=========================================================================================================
        # TYPEFORM INDICATORS FOR ITALICS, BOLD, UNDERLINE AND SCRIPT (ONLY IN UNIFIED ENGLISH BRAILLE (UEB))
        #=========================================================================================================
        #The following typeform indicators are only valid for English Braille. Should you write with
        #another Braille version than Unified English Braille (UEB), you would either need to alter 
        #the JSON file and include your own typeform indicators, or use the opening and 
        #closing character formatting RTF commands described below.
        
        #The Braille typeform indicators for italicized symbols, words and passages are the following:
        #Symbol (the next character will be written in italics): "⠨⠆"
        #Word (the entire word, up to the next space or the italics terminator ("⠨⠄") will be in italics): "⠨⠂"
        #Passage (the entire passage, up to the next italics terminator will be in italics): "⠨⠶"
        #The italics typeform indicators are mapped to the character style number 4
        #in the RTF prolog ("{\*\cs4\additive\f0\i \sbasedon3 Italics Character Style;}" by default).
        
        #The same logic holds for the following Braille typeform indicators:
        
        #The bold typeform indicators are mapped to the character style number 6
        #in the RTF prolog ("{\*\cs6\additive\f0\b \sbasedon3 Bold Character Style;}" by default).
        
        #Bold Symbol: "⠘⠆"
        #Bold Word: "⠘⠂"
        #Bold Passage: "⠘⠶"
        #Bold Terminator (for Bold Words and Passages): "⠘⠄"
        
        #The underline typeform indicators are mapped to the character style number 7
        #in the RTF prolog ("{\*\cs7\additive\f0\ul \sbasedon3 Underline Character Style;}" by default).
        
        #Underline Symbol: "⠸⠆"
        #Underline Word: "⠸⠂"
        #Underline Passage: "⠸⠶"
        #Underline Terminator (for Underline Words and Passages): "⠸⠄"
        
        #The script typeform indicators are mapped to the character style number 8 
        #in the RTF prolog ("{\*\cs8\additive\f0\fs36\b Heading Character Style;}" by default).
        
        #Script Symbol: "⠈⠆"
        #Script Word: "⠈⠂"
        #Script Passage: "⠈⠶"
        #Script Terminator (for Script Words and Passages): "⠈⠄"
        
        #It should be noted that the superscript and subscript UEB typeform indicators are not 
        #supported by the code. You will need to use the Braille RTF commands for these character 
        #formatting elements (see the "Other RTF Commands in Braille (All Languages)" section below).
        
        #=========================================================================================================
        # OTHER RTF COMMANDS IN BRAILLE (ALL LANGUAGES)
        #=========================================================================================================
        #Here is a list of other RTF commands with their default Braille values being parenthesized:
 
        #- "Line Break RTF Command in Braille" ("⠸⠡⠇⠔⠑['⠀']?"): Insert a line break.
        
        #- "Paragraph Break RTF Command in Braille" ("⠸⠡⠏⠜['⠀']?"): Insert a paragraph break. The code will automatically replace these with "\par\pard " to reset the paragraph settings to their default values.
        
        #- "Page Break RTF Command in Braille" ("⠸⠡⠏⠁⠛⠑['⠀']?"): Insert a page break.
        
        #- "Section Break RTF Command in Braille" ("⠸⠡⠎⠃⠅⠏⠁⠛⠑['⠀']?"): Insert a section break that also starts a new page.
        
        #- "Subscript RTF Command in Braille" ("⠸⠡⠎⠥⠃['⠀']?"): Subscript (e.g., "You need to drink plenty of H{\sub 2}O"), where the curly brackets delimit the subscript command.
        
        #- "Superscript RTF Command in Braille" ("⠸⠡⠎⠥⠏⠻['⠀']?"): Superscript (e.g., "This is the 1{\super st} time that I use RTF commands!").
        
        #- "Tab RTF Command in Braille" ("⠸⠡⠞⠁⠃['⠀']?"): Insert a tab.
        
        #- "Left Alignment RTF Command in Braille" ("⠸⠡⠟⠇['⠀']?"): Left alignment for this paragraph. Simply add the Braille form of "\ql " after "\par" (e.g., "\par\ql Your Left-Aligned Paragraph").
        
        #- "Right Alignment RTF Command in Braille" ("⠸⠡⠟⠗['⠀']?"): Right alignment for this paragraph. Simply add the Braille form of "\qr " after "\par" (e.g., "\par\qr Your Right-Aligned Paragraph").
        
        #- "Centered Alignment RTF Command in Braille" ("⠸⠡⠟⠉['⠀']?"): Center alignment for this paragraph. Simply add the Braille form of "\qc " after "\par" (e.g., "\par\qc Your Center Aligned Paragraph").
        
        #- "Justified Alignment RTF Command in Braille" ("⠸⠡⠟⠚['⠀']?"): Justified alignment for this paragraph. Simply add the Braille form of "\qj " after "\par" (e.g., "\par\qj Your Justified Paragraph").
        
        #- "Do Not Split This Paragraph RTF Command in Braille" ("⠸⠡⠅⠑⠑⠏⠝['⠀']?"): Do not split this paragraph from the next one on different pages, if possible. This is particularly useful for heading paragraphs, so that they would appear on the same page as the following paragraph. For example: "\par\qc\keepn Heading\par Next paragraph on the same page as the heading".
        grade_I_braille_mode_string = "Grade I Braille Mode"
        grade_I_braille_mode_json_dictionary_path = os.path.join(cwd, grade_I_braille_mode_string + ".json")
        
        grade_I_braille_mode_default_json_dictionary = {
            "English": 
            {
                "Line Break RTF Command in Braille":"⠸⠡⠇⠔⠑['⠀']?",
                "Paragraph Break RTF Command in Braille":"⠸⠡⠏⠜['⠀']?",
                "Page Break RTF Command in Braille":"⠸⠡⠏⠁⠛⠑['⠀']?",
                "Section Break RTF Command in Braille":"⠸⠡⠎⠃⠅⠏⠁⠛⠑['⠀']?",
                "Subscript RTF Command in Braille":"⠸⠡⠎⠥⠃['⠀']?",
                "Superscript RTF Command in Braille":"⠸⠡⠎⠥⠏⠻['⠀']?",
                "Tab RTF Command in Braille":"⠸⠡⠞⠁⠃['⠀']?",
                "Left Alignment RTF Command in Braille":"⠸⠡⠟⠇['⠀']?",
                "Right Alignment RTF Command in Braille":"⠸⠡⠟⠗['⠀']?",
                "Centered Alignment RTF Command in Braille":"⠸⠡⠟⠉['⠀']?",
                "Justified Alignment RTF Command in Braille":"⠸⠡⠟⠚['⠀']?",
                "Do Not Split This Paragraph RTF Command in Braille":"⠸⠡⠅⠑⠑⠏⠝['⠀']?",      
                "Typos Braille Designator":"⠿⠿",
                "Uppercase Prefix":"⠠",
                "Italics Opening RTF Command in Braille":r"⠸⠡⠊['⠀']?",
                "Italics Closing RTF Command in Braille":r"⠸⠡⠊⠼⠚['⠀']?",
                "Caps Opening RTF Command in Braille":r"⠸⠡⠉⠁⠏⠎['⠀']?",
                "Caps Closing RTF Command in Braille":r"⠸⠡⠉⠁⠏⠎⠼⠚['⠀']?",
                "Bold Opening RTF Command in Braille":r"⠸⠡⠃['⠀']?",
                "Bold Closing RTF Command in Braille":r"⠸⠡⠃⠼⠚['⠀']?",
                "Underline Opening RTF Command in Braille":r"⠸⠡⠥⠇['⠀']?",
                "Underline Closing RTF Command in Braille":r"⠸⠡⠥⠇⠼⠚['⠀']?",
                "Smallcaps Opening RTF Command in Braille":r"⠸⠡⠎⠉⠁⠏⠎['⠀']?",
                "Smallcaps Closing RTF Command in Braille":r"⠸⠡⠎⠉⠁⠏⠎⠼⠚['⠀']?",
                "Numeric Fraction Line":["⠌", "/"], 
                "Decimal Point Character":["⠲", "."], 
                "Thousandths Separator Character":["⠂", ","],
                "Character List":
                    [["⠁", "a"], ["⠃", "b"], ["⠉", "c"], ["⠙", "d"], ["⠑", "e"], ["⠋", "f"], ["⠛", "g"], 
                    ["⠓", "h"], ["⠊", "i"], ["⠚", "j"], ["⠅", "k"], ["⠇", "l"], ["⠍", "m"], ["⠝", "n"], 
                    ["⠕", "o"], ["⠏", "p"], ["⠟", "q"], ["⠗", "r"], ["⠎", "s"], ["⠞", "t"], ["⠥", "u"], 
                    ["⠧", "v"], ["⠺", "w"], ["⠭", "x"], ["⠽", "y"], ["⠵", "z"], ["⠂", ","], ["⠲", "."], 
                    ["⠦", "?"], ["⠖", "!"], ["⠄", "’"], ["⠤", "-"], ["⠒", ":"], ["⠆", ";"], ["⠶", "'"], 
                    ["⠶⠶", '"'], ["⠐⠠⠤", "—"], ["⠲⠲⠲", "…"], ["⠨⠣", "["], ["⠨⠜", "]"], ["⠈⠨⠣", "["], 
                    ["⠈⠨⠜", "]"], ["⠠⠨⠣", "["], ["⠠⠨⠜", "]"], ["⠠⠐⠣", "("], ["⠠⠐⠜", ")"], ["⠐⠣", "("], 
                    ["⠐⠜", ")"], ["⠸⠣", "{"], ["⠸⠜", "}"], ["⠠⠸⠣", "{"], ["⠠⠸⠜", "}"], ["⠈⠠⠹", "†"], 
                    ["⠈⠠⠻", "‡"], ["⠐⠖", "+"], ["⠐⠤", "-"], ["⠐⠦", "✕"], ["⠐⠲", "⋅"], ["⠐⠌", "÷"], 
                    ["⠈⠜", ">"], ["⠈⠣", "<"], ["⠐⠶", "="], ["⠈⠉", "¢"], ["⠈⠎", "$"], ["⠈⠑", "€"], 
                    ["⠈⠇", "£"], ["⠨⠴", "%"], ["⠘⠚", "°"], ["⠸⠹", "#"], ["⠈⠯", "&"], ["⠘⠉", "©"], 
                    ["⠘⠞", "™"], ["⠸⠲", "•"], ["⠈⠁", "@"], ["⠐⠔", "*"], ["⠠⠤", "—"], ["⠸⠌", "/"], 
                    ["⠸⠡", r"\\"], ["⠠⠦", "‘"], ["⠠⠴", "’"], ["⠈⠔", "∼"], ["⠐⠂", "〃"], ["⠘⠦", "“"], 
                    ["⠘⠴", "”"], ["⠘⠏", "¶"], ["⠘⠗", "®"], ["⠘⠎", "§"], ["⠨⠤", "_"], ["⠸⠦", "«"], 
                    ["⠸⠴", "»"], ["⠈⠽", "¥"], ["⠘⠰⠖", "¡"], ["⠘⠰⠦", "¿"], ["⠨⠍", "μ"], ["⠸⠖", "±"]] 
            }
        }
        #The "default_braille_json_dictionary" variable will hold the 
        #nested dictionary of default extended grade I English Braille data.  
        
        #The extended grade I Braille mode features an expanded set of Braille characters
        #(["⠯", "and"], ["⠿", "for"], ["⠷", "of"], ["⠮", "the"], ["⠾", "with"], ["⠣", "gh"],
        #["⠫", "ed"], ["⠻", "er"], ["⠪", "ow"], ["⠜", "ar"], ["⠬", "ing"], ["⠔", "in"], 
        #["⠢", "en"], ["⠡", "ch"], ["⠩", "sh"], ["⠹", "th"], ["⠱", "wh"], ["⠳", "ou"], 
        #["⠌", "st"]), which must all be used exclusively as groupsigns, except for 
        #'["⠯", "and"], ["⠿", "for"], ["⠷", "of"], ["⠮", "the"], ["⠾", "with"]', which 
        #may be used both as groupsigns and wordsigns.
        extended_grade_I_braille_mode_string = "Extended Grade I Braille Mode"
        extended_grade_I_braille_mode_json_dictionary_path = os.path.join(cwd, extended_grade_I_braille_mode_string + ".json")
        
        extended_grade_I_braille_mode_default_json_dictionary = {
            "English": 
            {
                "Line Break RTF Command in Braille":"⠸⠡⠇⠔⠑['⠀']?",
                "Paragraph Break RTF Command in Braille":"⠸⠡⠏⠜['⠀']?",
                "Page Break RTF Command in Braille":"⠸⠡⠏⠁⠛⠑['⠀']?",
                "Section Break RTF Command in Braille":"⠸⠡⠎⠃⠅⠏⠁⠛⠑['⠀']?",
                "Subscript RTF Command in Braille":"⠸⠡⠎⠥⠃['⠀']?",
                "Superscript RTF Command in Braille":"⠸⠡⠎⠥⠏⠻['⠀']?",
                "Tab RTF Command in Braille":"⠸⠡⠞⠁⠃['⠀']?",
                "Left Alignment RTF Command in Braille":"⠸⠡⠟⠇['⠀']?",
                "Right Alignment RTF Command in Braille":"⠸⠡⠟⠗['⠀']?",
                "Centered Alignment RTF Command in Braille":"⠸⠡⠟⠉['⠀']?",
                "Justified Alignment RTF Command in Braille":"⠸⠡⠟⠚['⠀']?",
                "Do Not Split This Paragraph RTF Command in Braille":"⠸⠡⠅⠑⠑⠏⠝['⠀']?", 
                "Typos Braille Designator":"⠿⠿",
                "Uppercase Prefix":"⠠",
                "Italics Opening RTF Command in Braille":r"⠸⠡⠊['⠀']?",
                "Italics Closing RTF Command in Braille":r"⠸⠡⠊⠼⠚['⠀']?",
                "Caps Opening RTF Command in Braille":r"⠸⠡⠉⠁⠏⠎['⠀']?",
                "Caps Closing RTF Command in Braille":r"⠸⠡⠉⠁⠏⠎⠼⠚['⠀']?",
                "Bold Opening RTF Command in Braille":r"⠸⠡⠃['⠀']?",
                "Bold Closing RTF Command in Braille":r"⠸⠡⠃⠼⠚['⠀']?",
                "Underline Opening RTF Command in Braille":r"⠸⠡⠥⠇['⠀']?",
                "Underline Closing RTF Command in Braille":r"⠸⠡⠥⠇⠼⠚['⠀']?",
                "Smallcaps Opening RTF Command in Braille":r"⠸⠡⠎⠉⠁⠏⠎['⠀']?",
                "Smallcaps Closing RTF Command in Braille":r"⠸⠡⠎⠉⠁⠏⠎⠼⠚['⠀']?",
                "Numeric Fraction Line":["⠌", "/"], 
                "Decimal Point Character":["⠲", "."], 
                "Thousandths Separator Character":["⠂", ","],
                "Character List":
                    [["⠁", "a"], ["⠃", "b"], ["⠉", "c"], ["⠙", "d"], ["⠑", "e"], ["⠋", "f"], ["⠛", "g"], 
                    ["⠓", "h"], ["⠊", "i"], ["⠚", "j"], ["⠅", "k"], ["⠇", "l"], ["⠍", "m"], ["⠝", "n"], 
                    ["⠕", "o"], ["⠏", "p"], ["⠟", "q"], ["⠗", "r"], ["⠎", "s"], ["⠞", "t"], ["⠥", "u"], 
                    ["⠧", "v"], ["⠺", "w"], ["⠭", "x"], ["⠽", "y"], ["⠵", "z"], ["⠂", ","], ["⠲", "."], 
                    ["⠦", "?"], ["⠖", "!"], ["⠄", "’"], ["⠤", "-"], ["⠒", ":"], ["⠆", ";"], ["⠶", "'"], 
                    ["⠶⠶", '"'], ["⠐⠠⠤", "—"], ["⠲⠲⠲", "…"], ["⠨⠣", "["], ["⠨⠜", "]"], ["⠈⠨⠣", "["], 
                    ["⠈⠨⠜", "]"], ["⠠⠨⠣", "["], ["⠠⠨⠜", "]"], ["⠠⠐⠣", "("], ["⠠⠐⠜", ")"], ["⠐⠣", "("], 
                    ["⠐⠜", ")"], ["⠸⠣", "{"], ["⠸⠜", "}"], ["⠠⠸⠣", "{"], ["⠠⠸⠜", "}"], ["⠈⠠⠹", "†"], 
                    ["⠈⠠⠻", "‡"], ["⠐⠖", "+"], ["⠐⠤", "-"], ["⠐⠦", "✕"], ["⠐⠲", "⋅"], ["⠐⠌", "÷"], 
                    ["⠈⠜", ">"], ["⠈⠣", "<"], ["⠐⠶", "="], ["⠈⠉", "¢"], ["⠈⠎", "$"], ["⠈⠑", "€"], 
                    ["⠈⠇", "£"], ["⠨⠴", "%"], ["⠘⠚", "°"], ["⠸⠹", "#"], ["⠈⠯", "&"], ["⠘⠉", "©"], 
                    ["⠘⠞", "™"], ["⠸⠲", "•"], ["⠈⠁", "@"], ["⠐⠔", "*"], ["⠠⠤", "—"], ["⠸⠌", "/"], 
                    ["⠸⠡", r"\\"], ["⠠⠦", "‘"], ["⠠⠴", "’"], ["⠈⠔", "∼"], ["⠐⠂", "〃"], ["⠘⠦", "“"], 
                    ["⠘⠴", "”"], ["⠘⠏", "¶"], ["⠘⠗", "®"], ["⠘⠎", "§"], ["⠨⠤", "_"], ["⠸⠦", "«"], 
                    ["⠸⠴", "»"], ["⠈⠽", "¥"], ["⠘⠰⠖", "¡"], ["⠘⠰⠦", "¿"], ["⠨⠍", "μ"], ["⠸⠖", "±"],
                    ["⠯", "and"], ["⠿", "for"], ["⠷", "of"], ["⠮", "the"], ["⠾", "with"], ["⠣", "gh"],
                    ["⠫", "ed"], ["⠻", "er"], ["⠪", "ow"], ["⠜", "ar"], ["⠬", "ing"], ["⠔", "in"], 
                    ["⠢", "en"], ["⠡", "ch"], ["⠩", "sh"], ["⠹", "th"], ["⠱", "wh"], ["⠳", "ou"], 
                    ["⠌", "st"]] 
            }
        }  

        #The "default_braille_json_dictionary" variable will hold the 
        #nested dictionary of coding mode Braille data.
        
        #The Coding Mode Braille JSON file will contain the basic alphanumerical Braille characters,
        #in addition to just about every character that may be needed to code. The extension may be 
        #specified under the "Code File Extension" JSON key, with the default being a Python file ("py").
        #The number of spaces that will replace the tab Braille characters is stored under the
        #"Number of Spaces for Tabs" JSON key.
        
        #Importantly, should you change the values of "New Line Braille Character" or 
        #"Tab Braille Character", the new line Braille character should not be found 
        #within the tab Braille character, or else instances of the former 
        #in the latter would automatically be changed to carriage returns 
        #(r"\n"), as the code deals with line breaks before tabs. This 
        #won't happen with the default values though, as they are 
        #both one caracter long and different:
        #    "New Line Braille Character":"⠸"
        #    "Tab Braille Character":"⠳"
        
        #Here is a list of all the default characters included in the Coding Mode Braille JSON file:
        # ["⠁", "a"], ["⠃", "b"], ["⠉", "c"], ["⠙", "d"], ["⠑", "e"], ["⠋", "f"], ["⠛", "g"], 
        # ["⠓", "h"], ["⠊", "i"], ["⠚", "j"], ["⠅", "k"], ["⠇", "l"], ["⠍", "m"], ["⠝", "n"], 
        # ["⠕", "o"], ["⠏", "p"], ["⠟", "q"], ["⠗", "r"], ["⠎", "s"], ["⠞", "t"], ["⠥", "u"], 
        # ["⠧", "v"], ["⠺", "w"], ["⠭", "x"], ["⠽", "y"], ["⠵", "z"], ["⠂", ","], ["⠲", "."], 
        # ["⠦", "?"], ["⠖", "!"], ["⠤", "-"], ["⠒", ":"], ["⠆", ";"], ["⠶", "="], ["⠹", "+"], 
        # ["⠐", "*"], ["⠔", "%"], ["⠯", "&"], ["⠱", "$"], ["⠻", "#"], ["⠐⠪", "<"], ["⠐⠕", ">"],
        # ["⠌", "/"], ["⠡", r"\\"], ["⠩", "^"], ["⠨", "|"], ["⠨⠣", "["], ["⠨⠜", "]"], ["⠈⠨⠣", "["], 
        # ["⠈⠨⠜", "]"], ["⠠⠨⠣", "["], ["⠠⠨⠜", "]"], ["⠠⠐⠣", "("], ["⠠⠐⠜", ")"], ["⠐⠣", "("], 
        # ["⠐⠜", ")"], ["⠸⠣", "{"], ["⠸⠜", "}"], ["⠠⠸⠣", "{"], ["⠠⠸⠜", "}"], ["⠄", "'"], 
        # ["⠴", '"'], ["⠢", "`"], ["⠈", "@"], ["⠬", "~"], ["⠤⠤", "_"]
        coding_braille_mode_string = "Coding Braille Mode"
        coding_braille_mode_json_dictionary_path = os.path.join(cwd, coding_braille_mode_string + ".json")
        
        #The default number of spaces that Braille tab characters 
        #will be replaced by in the coding Braille mode is set to 4.
        default_number_of_spaces_for_tabs = 4
        
        coding_braille_mode_default_json_dictionary = {
            "Coding Braille":
            {
                "Code File Extension":"py",
                "New Line Braille Character":"⠸",
                "Tab Braille Character":"⠳",
                "Number of Spaces for Tabs":4,
                "Typos Braille Designator":"⠿⠿",
                "Uppercase Prefix":"⠠",
                "Numeric Fraction Line":["⠌", "/"], 
                "Decimal Point Character":["⠲", "."],
                "Character List":
                    [["⠁", "a"], ["⠃", "b"], ["⠉", "c"], ["⠙", "d"], ["⠑", "e"], ["⠋", "f"], ["⠛", "g"], 
                    ["⠓", "h"], ["⠊", "i"], ["⠚", "j"], ["⠅", "k"], ["⠇", "l"], ["⠍", "m"], ["⠝", "n"], 
                    ["⠕", "o"], ["⠏", "p"], ["⠟", "q"], ["⠗", "r"], ["⠎", "s"], ["⠞", "t"], ["⠥", "u"], 
                    ["⠧", "v"], ["⠺", "w"], ["⠭", "x"], ["⠽", "y"], ["⠵", "z"], ["⠂", ","], ["⠲", "."], 
                    ["⠦", "?"], ["⠖", "!"], ["⠤", "-"], ["⠒", ":"], ["⠆", ";"], ["⠶", "="], ["⠹", "+"], 
                    ["⠐", "*"], ["⠔", "%"], ["⠯", "&"], ["⠱", "$"], ["⠻", "#"], ["⠐⠪", "<"], ["⠐⠕", ">"],
                    ["⠌", "/"], ["⠡", r"\\"], ["⠩", "^"], ["⠨", "|"], ["⠨⠣", "["], ["⠨⠜", "]"], ["⠈⠨⠣", "["], 
                    ["⠈⠨⠜", "]"], ["⠠⠨⠣", "["], ["⠠⠨⠜", "]"], ["⠠⠐⠣", "("], ["⠠⠐⠜", ")"], ["⠐⠣", "("], 
                    ["⠐⠜", ")"], ["⠸⠣", "{"], ["⠸⠜", "}"], ["⠠⠸⠣", "{"], ["⠠⠸⠜", "}"], ["⠄", "'"], 
                    ["⠴", '"'], ["⠢", "`"], ["⠈", "@"], ["⠬", "~"], ["⠤⠤", "_"]]      
            }
        }
        
        #The user will chose the Braille mode using the numbers 1-3, which will be used 
        #as keys to access the "dict_of_coding_mode_number_keys_to_coding_mode_string_values"
        #dictionary and retrieve the corresponding Braile mode's label string.
        dict_of_coding_mode_number_keys_to_coding_mode_string_values = {1:grade_I_braille_mode_string, 2:extended_grade_I_braille_mode_string, 3:coding_braille_mode_string}

        us_letter_format_string = "US Letter"
        a4_format_string = "A4"
        #The user will chose the page format using the numbers 1 or 2, which will be used 
        #as keys to access the "dict_of_a4_us_letter_format_number_keys_to_string_values"
        #dictionary and retrieve the corresponding Braile mode's label string, where 
        #"US Letter" maps to the key 1 and "A4" to 2.
        dict_of_a4_us_letter_format_number_keys_to_string_values = {1:us_letter_format_string, 2:a4_format_string}

        #The user will chose the OCR output file format using the numbers 1 ("RTF") or 2 ("TXT"), which 
        #will be used as keys to access the "dict_of_ocr_output_file_format_number_keys_to_string_values"
        #dictionary and retrieve the corresponding file format string.
        dict_of_ocr_output_file_format_number_keys_to_string_values = {1:"RTF", 2:"TXT"}

        #SCAN PROCESSING SETTINGS
        dpi_setting_comment_string = f"The 'Scan Resolution in DPI', with possible values of 100 and above, corresponds to the resolution, in dots per inch (DPI), of the scanned scoresheet JPEG files located in the '{scans_folder_name}' subfolder. A scan resolution of 200 DPI gives small file sizes and works reasonably well in terms of accuracy (default setting: 200)."
        number_of_standard_deviations_for_detecting_dots_comment_string = "The 'Braille Dot Detection Multiplier' is used to calculate a grayscale threshold value that will allow to detect if there is a dot in a given Braille cell subcell. It will determine the number of standard deviations (the number needs to above zero and may contain decimals) that will be subtracted from the mean grayscale value of all pixels within every subcell of the blank Braille grid page scan. If a given subcell average grayscale value in your written Braille scans falls below (is darker than) the following threshold, then it will be detected as a Braille dot in that subcell:  mean - 'Braille Dot Detection Multiplier' * standard deviation, assuming a normal distribution of pixel values, where the pixel values are distributed within about 3 standard deviations on either side of the mean. A value of 'Braille Dot Detection Multiplier' of zero will give the mean as a threshold, while increasingly large positive values will select for darker and darker subcells for dot detection (default setting: 20.0)."
        brightness_level_comment_string = "The 'Brightness Level' corresponds to the extent to which the R, G and B values (each between 0 and 255) will be lightened or darkened (for negative brightness values). This can be useful to bleach out residual smudges on the page from erasing pencil marks (default setting: 20)."
        contrast_level_comment_string = "The 'Contrast Level' setting will adjust the contrast level of the JPEG scan images, with a contrast level of one resulting in no changes, a value less than one and greater than zero decreasing the contrast, and a value above one increasing the contrast (default setting: 1.0, or no changes)."
        paper_color_filter_threshold_comment_string = "The 'Paper Color Filter Threshold', with possible values spanning from 0 to 255, inclusively, will determine the R, G and B value cutoff point above which the pixels on the brightness- and contrast-adjusted image will be set to 255, with the other pixels remaining the same. For example, a threshold of 245 would set all the R, G and B pixel values lighter than it (greater than 245) to 255 and the other R, G and B pixel values would be unchanged (default setting: 255, or no changes)."
        ocr_output_file_format_comment_string = "The 'OCR Output File Format', with possible values of 'RTF' (Rich Text Format File) or 'TXT' (Regular Text File), will determine the file extension of the optical character recognition (OCR) output file (default setting: RTF)."
        auto_collate_mode_comment_string = "The 'Auto Collate Mode', when turned ON, will automatically collate double-sided pages that you have scanned in simplex mode (e.g., on an all-in-one printer's multi-page scanner that only scans one side at a time), retrieving the stack after scanning the right-hand pages and then scanning the left-hand pages without reordering them, with the scan file names then starting with 'back'. Should you have scanned the pages sequentially on a flatbed or duplex scanner, leave this setting to its default OFF value (default setting: False or OFF)."
        current_braille_mode_comment_string = f"The 'Current Braille Mode' setting, with possible values of 1 for {grade_I_braille_mode_string}, 2 for {extended_grade_I_braille_mode_string} or 3 for {coding_braille_mode_string}, will determine which correspondingly named Braille JSON file is used to transcribe the Braille into printed form. The first ('{grade_I_braille_mode_string}') and second ('{extended_grade_I_braille_mode_string}') modes are for writing normal text, with the latter including grade II characters that must all exclusively be used as groupsigns, except for ['⠯', 'and'], ['⠿', 'for'], ['⠷', 'of'], ['⠮', 'the'], ['⠾', 'with'], which may be used both as groupsigns and wordsigns. The third mode ('{coding_braille_mode_string}') is for generating code files. You are free to modify these JSON files should you be using another Braille version than Unified English Braille (UEB), and the code will let you know should there be any ambiguities in your modified JSON files that need to be addressed (default setting: 1, or '{grade_I_braille_mode_string}')."
        #BLANK BRAILLE CELL PDF DOCUMENT SETTINGS
        current_US_Letter_or_A4_format_string_comment_string = "The 'A4 or US Letter Format Selection' will indicate which paper format, A4 or US Letter, is to be used when generating the blank notebook pages PDF document and when processing your scans (default setting: US Letter)."
        braille_cell_line_pixel_width_comment_string = "The 'Braille Cell Line Pixel Width', with possible values of 1 or above, will determine the line width in pixels of the lines making up the Braille cells of the blank notebook pages PDF document, at a resolution of 300 dpi (default setting 3)."
        braille_cell_line_color_rgb_tuple_string_comment_string = "The 'Braille Cell Line RGB or Hex Code Color' will set the color of the lines of Braille cell grid of the PDF template. The color needs to either be specified as RGB values. It also helps with the dot detection to have the lines be rather light in color, so that your Braille dots may stand out more (e.g., '255, 0, 0' for red) or a hex code (e.g., 'ff0000' for red) (default setting: 225, 225, 225)."
        do_write_page_numbers_comment_string = "The 'Print Page Numbers Mode', when turned on, will include page numbers in the lower outer corners of the blank notebook pages PDF document (default setting: True, or ON)." 
        page_numbers_text_color_rgb_tuple_string_comment_string = "The 'Page Numbers Font RGB or Hex Code Color' will set the color of the page numbers that will be written in the lower outer corners of the blank notebook pages PDF document generated by the code. The color needs to either be specified as RGB values (e.g., '255, 0, 0' for red) or a hex code (e.g., 'ff0000' for red) (default setting: 125, 125, 125)."
        page_numbers_font_size_comment_string = "The 'Page Numbers Font Size', with possible values of 1 or above, will determine the font size in pixels of the page numbers that will be written in the lower outer corners of the blank notebook pages PDF document generated by the code (default setting: 60)."
        number_of_pages_comment_string = "The 'Total Number of Notebook Pages to Generate', with possible values of 1 or above, represents the total number of Braille cell grid pages that will be present within the blank notebook pages PDF document generated by the code (default setting: 100)."
        starting_page_number_comment_string = "The 'Notebook Starting Page Number', with possible values of 1 or above, indicates the page number of the first page of the blank notebook pages PDF document generated by the code. It is recommended to choose an odd number, as the first page generated in the PDF document will be a right-handed page (default setting: 1)."
        generate_notebook_pages_in_duplex_mode_comment_string = "The 'Generate Notebook Pages in Duplex Mode' setting will determine whether or not the blank notebook pages will be generated in duplex printing mode, with the gutter margin mirrored between odd and even pages. If it is set to OFF (False), then the gutter margins (0.75 inches to allow for the perforation of the notebook pages) will only be on the left-hand side of the pages, as the pages would then be printed single-sided (default setting: True, or ON)."
        pdf_quality_percentage_comment_string = "The 'PDF Document JPEG Image Quality Percentage', with possible values between 1 and 100, will determine the quality of the compressed JPEG page images embedded in the blank notebook pages PDF document (default value: 75)."
     
        default_body_font_size_half_points = 24
        default_headings_font_size_half_points = 36
        #Here are the different parts making up the RTF prolog text 
        #(Please refer to the following excellent reference on RTF, "RTF Pocket Guide",
        #by Sean M. Burke, published by O'Reilly in 2003 for more details):
        #1- "{\rtf1" (required) : indicates that the RTF document is in the version 1, 
        #which is the only ever released version.
        #2- "\ansi" (required) : describes the character set for the RTF file.
        #3- "\deff0" (required) : sets the default font as the font number zero in the font table (f0).
        #4- "\fonttbl" (required) : lists all of the fonts used in the document. 
        #Each separate font entry must end with a semicolon before the closing curly bracket.
        #5- "\stylesheet" (required) : lists all of the character ("\csN") and paragraph ("\sN") styles,
        #with "N" representing the style number.
        
        #When modifying the character styles ("\csN", where N is the index of the character style) 
        #of the RTF prolog text file "rtf_prolog.txt", it is important to keep them numbered as such:
        #\cs4: Italics Character Style
        #\cs5: Caps Character Style
        #\cs6: Bold Character Style
        #\cs7: Underline Character Style
        #\cs8: Script Braille Formatting Indicator Character Style
        #\cs9: Smallcaps Character Style
        
        #Also, you must avoid including spaces between any formatting commands and you need to include 
        #a space after your last formatting command, as in the following example:

        #{\*\cs4\additive\f0\fs{default_body_font_size_half_points}\i \sbasedon3 Italics Character Style;}
        
        #The reason for this is that the code procedurally extracts all of the formatting information 
        #from these styles when applying character style information.
        
        #**IMPORTANT**: Make sure to indent the prolog with tabs "\t" and not with spaces, 
        #as any spaces in the indentations will be retained at the very start of your document.
        default_rtf_prolog_text = f"""{{\\rtf1\\ansi\\deff0
{{\\fonttbl
\t{{\\f0\\froman Times;}}{{\\f1\\fswiss Arial;}}{{\\f2\\modern Lucida Console;}}
}}
{{\\stylesheet 
\t{{\\s0\\ql\\f0\\fs{default_body_font_size_half_points} Default Left-Aligned Body Text Paragraph Style;}}
\t{{\\s1\\qc\\f0\\fs{default_body_font_size_half_points} \\sbasedon0 Centered Body Text Paragraph Style;}}
\t{{\\s2\\qr\\f0\\fs{default_body_font_size_half_points} \\sbasedon0 Right-Aligned Body Text Paragraph Style;}}
\t{{\\s3\\qj\\f0\\fs{default_body_font_size_half_points} \\sbasedon0 Justified Body Text Paragraph Style;}}
\t{{\\*\\cs3\\f0\\fs{default_body_font_size_half_points} Default Character Style;}}
\t{{\\*\\cs4\\additive\\f0\\i \\sbasedon3 Italics Character Style;}}
\t{{\\*\\cs5\\additive\\f0\\caps \\sbasedon3 Caps Character Style;}}
\t{{\\*\\cs6\\additive\\f0\\b \\sbasedon3 Bold Character Style;}}
\t{{\\*\\cs7\\additive\\f0\\ul \\sbasedon3 Underline Character Style;}}
\t{{\\*\\cs8\\additive\\f0\\fs{default_headings_font_size_half_points}\\b Heading Character Style;}}
\t{{\\*\\cs9\\additive\\f0\\scaps \\sbasedon3 Small Caps Character Style;}}
\t{{\\*\\cs10\\additive\\f2 \\sbasedon3 Monospace Character Style;}}
}}
\\plain\\fs{default_body_font_size_half_points}\\widowctrl\\hyphauto\\ftnbj """
        
        rtf_prolog_file_name = "rtf_prolog.txt"
        if not os.path.exists(rtf_prolog_file_name):
            with open(rtf_prolog_file_name, "w", encoding="utf-8") as f:
                f.write(default_rtf_prolog_text)
     
        main()

    except Exception as e:
        #The function "get_terminal_dimensions()" will return the number of columns 
        #and rows in the console, to allow to properly format the text and dividers.
        columns, lines = get_terminal_dimensions()
        troubleshooting_step_1_string = textwrap.fill("1. Please manually back up 'settings.json' if you need to salvage your user settings.", width=columns)
        troubleshooting_step_2_string = textwrap.fill("2. Once backed up, you can delete the original copy of 'settings.json' in the root folder to reset to the default settings and launch the app again.", width=columns)

        print("\n" + "=" * columns)
        print("CRITICAL ERRROR ENCOUNTERED")
        print("\nDetails:", e)
        print("\n" + "=" * columns)

        print("\nTroubleshooting Steps:\n")
        print(troubleshooting_step_1_string)
        print(troubleshooting_step_2_string)

        #The function "write_entry_in_error_log()" will write 
        #the full technical traceback error to the error log.
        write_entry_in_error_log()

        #Exit with error code
        sys.exit(1)''')
        
        with open("README.txt", "w", encoding="utf-8") as f:
            f.write(README_STRING)

        with open("LICENSE.txt", "w", encoding="utf-8") as f:
            f.write(LICENSE_STRING)

        with open("source_code.py", "w", encoding="utf-8") as f:
            f.write(SOURCE_CODE_STRING)
        
        #=================================================================================== 
        #GLOBAL VARIABLES 
        #===================================================================================
        press_any_key_string = "\nPress any key to continue.\n"
        cwd = os.getcwd()
        scans_folder_name = "Scans"
        scans_folder_path = os.path.join(cwd, scans_folder_name)
        ocr_results_folder_name = "OCR Results"
        ocr_results_folder_path = os.path.join(cwd, ocr_results_folder_name)
        blank_grid_folder_name = "Blank Braille Cell Grid Scan"
        blank_grid_folder_path = os.path.join(scans_folder_path, blank_grid_folder_name)
        page_numbers_font_folder_name = "Page Numbers Font TTF file"
        page_numbers_font_path = os.path.join(page_numbers_font_folder_name)
       
        black_square_side_dimension_in_template = 50
        quarter_inch_margin_pixels_at_300_dpi = 75
        one_inch_in_pixels_at_300_dpi = 300
        gutter_margin_pixels_at_300_dpi = 225
        excluded_border_pixels = 25 
        braille_cell_inner_square_dimension = 25
        braille_cell_width = braille_cell_inner_square_dimension * 2
        braille_cell_height = braille_cell_inner_square_dimension * 3
        horizontal_spacer_between_braille_cells = 12
        vertical_spacer_between_braille_cells = 25
        
        empty_braille_cell_placeholder_string = "empty Braille cell"
        
        #Every subcell of every Braille cell of every row will be screened 
        #to see if that subcell's grayscale value falls below the threshold 
        #for Braille dot detection. As the subcell grayscale values were 
        #added in the same order in which Braille dots are labeled (1, 2, 3 
        #in the left column and then 4, 5, and 6 in the right column) then 
        #the Braille character may be designated by a string of Braille 
        #dots corresponding to the subcell index plus one (as the "j" 
        #index is zero-indexed). The "braille_cell_dot_string" string
        #will be used to get the actual Braille character corresponding 
        #to that Braille cell by accessing the dictionary of Braille cell 
        #dot strings  keys to unicode Braille character values 
        #"dictionary_of_braille_cell_dot_string_keys_to_braille_character_values_for_all_64_characters".
        dictionary_of_braille_cell_dot_string_keys_to_braille_character_values_for_all_64_characters = {
            "1":"⠁", "12":"⠃", "14":"⠉", "145":"⠙", "15":"⠑", "124":"⠋", "1245":"⠛", "125":"⠓", "24":"⠊", "245":"⠚", 
            "13":"⠅", "123":"⠇", "134":"⠍", "1345":"⠝", "135":"⠕", "1234":"⠏", "12345":"⠟", "1235":"⠗", "234":"⠎", "2345":"⠞", 
            "136":"⠥", "1236":"⠧", "1346":"⠭", "13456":"⠽", "1356":"⠵", "12346":"⠯", "123456":"⠿", "12356":"⠷", "2346":"⠮", "23456":"⠾",
            "16":"⠡", "126":"⠣", "146":"⠩", "1456":"⠹", "156":"⠱", "1246":"⠫", "12456":"⠻", "1256":"⠳", "246":"⠪", "2456":"⠺",
            "2":"⠂", "23":"⠆", "25":"⠒", "256":"⠲", "26":"⠢", "235":"⠖", "2356":"⠶", "236":"⠦", "35":"⠔", "356":"⠴",
            "34":"⠌", "346":"⠬", "3456":"⠼", "345":"⠜", "3":"⠄", "36":"⠤",
            "4":"⠈", "45":"⠘", "456":"⠸", "5":"⠐", "46":"⠨", "56":"⠰", "6":"⠠", empty_braille_cell_placeholder_string:"⠀"            
        }
        
        dictionary_of_braille_character_keys_to_braille_cell_dot_string_values_for_all_64_characters = {
            "⠁":"1", "⠃":"12", "⠉":"14", "⠙":"145", "⠑":"15", "⠋":"124", "⠛":"1245", "⠓":"125", "⠊":"24", "⠚":"245", 
            "⠅":"13", "⠇":"123", "⠍":"134", "⠝":"1345", "⠕":"135", "⠏":"1234", "⠟":"12345", "⠗":"1235", "⠎":"234", "⠞":"2345", 
            "⠥":"136", "⠧":"1236", "⠭":"1346", "⠽":"13456", "⠵":"1356", "⠯":"12346", "⠿":"123456", "⠷":"12356", "⠮":"2346", "⠾":"23456",
            "⠡":"16", "⠣":"126", "⠩":"146", "⠹":"1456", "⠱":"156", "⠫":"1246", "⠻":"12456", "⠳":"1256", "⠪":"246", "⠺":"2456",
            "⠂":"2", "⠆":"23", "⠒":"25", "⠲":"256", "⠢":"26", "⠖":"235", "⠶":"2356", "⠦":"236", "⠔":"35", "⠴":"356",
            "⠌":"34", "⠬":"346", "⠼":"3456", "⠜":"345", "⠄":"3", "⠤":"36",
            "⠈":"4", "⠘":"45", "⠸":"456", "⠐":"5", "⠨":"46", "⠰":"56", "⠠":"6", "⠀":empty_braille_cell_placeholder_string            
        }
        
        #The following three final-letter groupsigns map to printed English suffixes (less, ness, sion)
        #that can also form whole words. These Braille groupsigns therefore cannot be used to
        #designate a whole word, in order to avoid such ambiguities as " ⠰⠎ " meaning "grade 1 's'".
        #Substitutions are thus made only if the matches are preceded by a Braille character that maps
        #to a letter or to letters. Because of this ambiguity, the transcription of the final-letter
        #groupsign "ness" needs to be done before dealing with the Grade I. Handling the final-letter
        #groupsigns "less" and "sion" before dealing with Grade I shouldn't pose a problem,
        #as the first character of both these groupsigns ("⠨") isn't a letter and therefore wouldn't
        #be found in a Group I passage.
        braille_alphabet = ["⠁", "⠃", "⠉", "⠙", "⠑", "⠋", "⠛", "⠓", "⠊", "⠚", "⠅", "⠇", "⠍", "⠝",
        "⠕", "⠏", "⠟", "⠗", "⠎", "⠞", "⠥", "⠧", "⠺", "⠭", "⠽", "⠵", "a", "b", "c", "d", "e", "f",
        "g", "h", "i", "j", "k", "l", "m", "n", "o", "p", "q", "r", "s", "t", "u", "v", "w", "x", "y", "z"]
        contraction_characters = ["⠡", "⠩", "⠹", "⠱", "⠳", "⠌", "⠣", "⠫", "⠻", "⠪", "⠜", "⠬",
        "⠲", "⠢", "⠔", "⠯", "⠿", "⠷", "⠮", "⠾"]

        #The "default_braille_json_dictionary" variable will hold the 
        #nested dictionary of default grade I English Braille data.

        #Here is a description of the JSON keys with their default values being parenthesized.
        #You may modify the JSON files, however the code relies on the JSON dictionary key labels 
        #(e.g., "Line Break RTF Command in Braille") to extract the Braille string values corresponding 
        #to these keys. You must then only modify the values (e.g., "⠸⠡⠇⠔⠑['⠀']?" for the 
        #"Line Break RTF Command in Braille" JSON key mentioned above), while making sure that 
        #any new values are not found within other values of the JSON dictionary, with the exception 
        #of opening and closing character formatting RTF commands (more on that below). The reason 
        #for this is that the code changes the Braille RTF commands sequentially and you do not want 
        #one of these substitutions to happen in the middle of a different RTF command. For example, 
        #"⠸⠡⠃" ("\b") could also be found within a hypothetical RTF command "⠸⠡⠃⠕⠇⠙" ("\bold") 
        #that you would have included in the Braille JSON file for illustration purposes only, 
        #which would lead to "\b⠕⠇⠙" if the former were processed before the latter.
        
        #=========================================================================================================
        # AUTOMATIC TYPO REMOVAL
        #=========================================================================================================
        #"Typos Braille Designator" ("⠿⠿"): The sequence of Braille characters that will automatically be removed by the code.
        #Should you write Braille in ink, you could simply fill the typo with dots and include another full cell after it.
        
        #=========================================================================================================
        # NUMERIC CHARACTERS
        #=========================================================================================================
        #Any consecutive sequence of Braille characters between a-j and decimal points ("." in English), 
        #thousandths separators ("," in English) or numeric fraction lines ("/"), of which sequence is 
        #preceded by a numeric mode indicator Braille character ("⠼") will be transcribed in numeric format.
        #For example, "⠼⠁⠃⠉⠂⠙⠑⠋⠲⠛⠓" would be transcribed to "123,456.78", and "⠼⠁⠌⠃" would be transcribed to "1/2".
        
        #"Numeric Fraction Line" ("⠌", "/")
        #"Decimal Point Character" ("⠲", ".")
        #"Thousandths Separator Character" ("⠂", ",")
        
        #=========================================================================================================
        # UPPERCASE CHARACTERS (ALL LANGUAGES), UPPERCASE WORDS AND PASSAGES (ONLY IN UNIFIED ENGLISH BRAILLE (UEB))
        #=========================================================================================================
        #"Uppercase Prefix" ("⠠"): The uppercase prefix that may be used before a Braille letter in order to capitalize it, 
        #or before a word ("⠠⠠") to capitalize the entire word (or up to the capitalization terminator symbol ("⠠⠄"), 
        #or before a passage ("⠠⠠⠠") to capitalize every letter up to the capitalization terminator symbol.
        #The uppercase typeform indicators are mapped to the character style number 5 
        #in the RTF prolog ("{\*\cs5\additive\f0\caps \sbasedon3 Caps Character Style;}" by default).
        
        #Should you be using a Braille version other than Unified English Braille (UEB), you could possibly need 
        #to change the value of the key "Uppercase Prefix" in the Braille JSON dictionaries.
        
        #=========================================================================================================
        # RTF CHARACTER FORMATTING COMMANDS IN BRAILLE (ALL LANGUAGES)
        #=========================================================================================================
        #The italics, bold, underline, caps and small caps opening and closing RTF commands 
        #give you another option to format your text. These work in any language, provided 
        #that you set the corresponding JSON dictionary values to unambiguous search queries,
        #and that the closing RTF commands end with the numeral zero ("⠼⠚") before any optional 
        #spaces (['⠀']?).
        
        #Italics Opening RTF Command: "\i", default Braille value of r"⠸⠡⠊['⠀']?", 
        #where ['⠀']? means the presence of zero or one empty Braille cell 
        #(**it should be noted that the '⠀' character is an empty Braille cell and not a space!**) 
        #Italics Closing RTF Command: "\i0", default Braille value of r"⠸⠡⠊⠼⠚['⠀']?"
        
        #Bold Opening RTF Command: "\b", default Braille value of r"⠸⠡⠃['⠀']?"
        #Bold Closing RTF Command: "\b0", default Braille value of r"⠸⠡⠃⠼⠚['⠀']?"
        
        #Underline Opening RTF Command: "\ul", default Braille value of r"⠸⠡⠥⠇['⠀']?"
        #Underline Closing RTF Command: "\ul0", default Braille value of r"⠸⠡⠥⠇⠼⠚['⠀']?"
        
        #Caps Opening RTF Command: "\caps", default Braille value of r"⠸⠡⠉⠁⠏⠎['⠀']?"
        #Caps Closing RTF Command: "\caps0", default Braille value of r"⠸⠡⠉⠁⠏⠎⠼⠚['⠀']?"
        
        #Small caps Opening RTF Command: "\scaps", default Braille value of r"⠸⠡⠎⠉⠁⠏⠎['⠀']?"
        #Small caps Closing RTF Command: "\scaps0", default Braille value of r"⠸⠡⠎⠉⠁⠏⠎⠼⠚['⠀']?"  
        
        #=========================================================================================================
        # A NOTE ON OPTIONAL SPACES FOLLOWING RTF COMMANDS
        #=========================================================================================================
        #RTF commands such as "\b " include an optional space after them, which does not show up 
        #in the rendered RTF document when opened in a word processor. Therefore, should you want 
        #to include a space in your text after an RTF command, it will be important to include **two**
        #spaces after it. For example, the string that was transcribed from Braille: "Some\b  Bold\b0 text"
        #would give the following result when rendered, where bold text is flanked by two asterisks
        #in this text file: "Some **Bold**text". Notice the missing space between "**Bold**" and "text" 
        #because only one space was included in the original text.
        
        #Of note, any text following a backslash "\" in the transcribed text that is not recognized as 
        #a valid RTF command will typically not be displayed in a word processor, although it will still 
        #be visible when opening the RTF file in a simple text editor like Notepad.
        
        #Also, there are no optional spaces after RTF escapes. If you were to manually escape a special character,
        #any spaces included after the RTF escapes would make their way into the final document (e.g., "\'a9 2027" 
        #would be displayed as "© 2027" in your word processor).
        
        #=========================================================================================================
        # TYPEFORM INDICATORS FOR ITALICS, BOLD, UNDERLINE AND SCRIPT (ONLY IN UNIFIED ENGLISH BRAILLE (UEB))
        #=========================================================================================================
        #The following typeform indicators are only valid for English Braille. Should you write with
        #another Braille version than Unified English Braille (UEB), you would either need to alter 
        #the JSON file and include your own typeform indicators, or use the opening and 
        #closing character formatting RTF commands described below.
        
        #The Braille typeform indicators for italicized symbols, words and passages are the following:
        #Symbol (the next character will be written in italics): "⠨⠆"
        #Word (the entire word, up to the next space or the italics terminator ("⠨⠄") will be in italics): "⠨⠂"
        #Passage (the entire passage, up to the next italics terminator will be in italics): "⠨⠶"
        #The italics typeform indicators are mapped to the character style number 4
        #in the RTF prolog ("{\*\cs4\additive\f0\i \sbasedon3 Italics Character Style;}" by default).
        
        #The same logic holds for the following Braille typeform indicators:
        
        #The bold typeform indicators are mapped to the character style number 6
        #in the RTF prolog ("{\*\cs6\additive\f0\b \sbasedon3 Bold Character Style;}" by default).
        
        #Bold Symbol: "⠘⠆"
        #Bold Word: "⠘⠂"
        #Bold Passage: "⠘⠶"
        #Bold Terminator (for Bold Words and Passages): "⠘⠄"
        
        #The underline typeform indicators are mapped to the character style number 7
        #in the RTF prolog ("{\*\cs7\additive\f0\ul \sbasedon3 Underline Character Style;}" by default).
        
        #Underline Symbol: "⠸⠆"
        #Underline Word: "⠸⠂"
        #Underline Passage: "⠸⠶"
        #Underline Terminator (for Underline Words and Passages): "⠸⠄"
        
        #The script typeform indicators are mapped to the character style number 8 
        #in the RTF prolog ("{\*\cs8\additive\f0\fs36\b Heading Character Style;}" by default).
        
        #Script Symbol: "⠈⠆"
        #Script Word: "⠈⠂"
        #Script Passage: "⠈⠶"
        #Script Terminator (for Script Words and Passages): "⠈⠄"
        
        #It should be noted that the superscript and subscript UEB typeform indicators are not 
        #supported by the code. You will need to use the Braille RTF commands for these character 
        #formatting elements (see the "Other RTF Commands in Braille (All Languages)" section below).
        
        #=========================================================================================================
        # OTHER RTF COMMANDS IN BRAILLE (ALL LANGUAGES)
        #=========================================================================================================
        #Here is a list of other RTF commands with their default Braille values being parenthesized:
 
        #- "Line Break RTF Command in Braille" ("⠸⠡⠇⠔⠑['⠀']?"): Insert a line break.
        
        #- "Paragraph Break RTF Command in Braille" ("⠸⠡⠏⠜['⠀']?"): Insert a paragraph break. The code will automatically replace these with "\par\pard " to reset the paragraph settings to their default values.
        
        #- "Page Break RTF Command in Braille" ("⠸⠡⠏⠁⠛⠑['⠀']?"): Insert a page break.
        
        #- "Section Break RTF Command in Braille" ("⠸⠡⠎⠃⠅⠏⠁⠛⠑['⠀']?"): Insert a section break that also starts a new page.
        
        #- "Subscript RTF Command in Braille" ("⠸⠡⠎⠥⠃['⠀']?"): Subscript (e.g., "You need to drink plenty of H{\sub 2}O"), where the curly brackets delimit the subscript command.
        
        #- "Superscript RTF Command in Braille" ("⠸⠡⠎⠥⠏⠻['⠀']?"): Superscript (e.g., "This is the 1{\super st} time that I use RTF commands!").
        
        #- "Tab RTF Command in Braille" ("⠸⠡⠞⠁⠃['⠀']?"): Insert a tab.
        
        #- "Left Alignment RTF Command in Braille" ("⠸⠡⠟⠇['⠀']?"): Left alignment for this paragraph. Simply add the Braille form of "\ql " after "\par" (e.g., "\par\ql Your Left-Aligned Paragraph").
        
        #- "Right Alignment RTF Command in Braille" ("⠸⠡⠟⠗['⠀']?"): Right alignment for this paragraph. Simply add the Braille form of "\qr " after "\par" (e.g., "\par\qr Your Right-Aligned Paragraph").
        
        #- "Centered Alignment RTF Command in Braille" ("⠸⠡⠟⠉['⠀']?"): Center alignment for this paragraph. Simply add the Braille form of "\qc " after "\par" (e.g., "\par\qc Your Center Aligned Paragraph").
        
        #- "Justified Alignment RTF Command in Braille" ("⠸⠡⠟⠚['⠀']?"): Justified alignment for this paragraph. Simply add the Braille form of "\qj " after "\par" (e.g., "\par\qj Your Justified Paragraph").
        
        #- "Do Not Split This Paragraph RTF Command in Braille" ("⠸⠡⠅⠑⠑⠏⠝['⠀']?"): Do not split this paragraph from the next one on different pages, if possible. This is particularly useful for heading paragraphs, so that they would appear on the same page as the following paragraph. For example: "\par\qc\keepn Heading\par Next paragraph on the same page as the heading".
        grade_I_braille_mode_string = "Grade I Braille Mode"
        grade_I_braille_mode_json_dictionary_path = os.path.join(cwd, grade_I_braille_mode_string + ".json")
        
        grade_I_braille_mode_default_json_dictionary = {
            "English": 
            {
                "Line Break RTF Command in Braille":"⠸⠡⠇⠔⠑['⠀']?",
                "Paragraph Break RTF Command in Braille":"⠸⠡⠏⠜['⠀']?",
                "Page Break RTF Command in Braille":"⠸⠡⠏⠁⠛⠑['⠀']?",
                "Section Break RTF Command in Braille":"⠸⠡⠎⠃⠅⠏⠁⠛⠑['⠀']?",
                "Subscript RTF Command in Braille":"⠸⠡⠎⠥⠃['⠀']?",
                "Superscript RTF Command in Braille":"⠸⠡⠎⠥⠏⠻['⠀']?",
                "Tab RTF Command in Braille":"⠸⠡⠞⠁⠃['⠀']?",
                "Left Alignment RTF Command in Braille":"⠸⠡⠟⠇['⠀']?",
                "Right Alignment RTF Command in Braille":"⠸⠡⠟⠗['⠀']?",
                "Centered Alignment RTF Command in Braille":"⠸⠡⠟⠉['⠀']?",
                "Justified Alignment RTF Command in Braille":"⠸⠡⠟⠚['⠀']?",
                "Do Not Split This Paragraph RTF Command in Braille":"⠸⠡⠅⠑⠑⠏⠝['⠀']?",      
                "Typos Braille Designator":"⠿⠿",
                "Uppercase Prefix":"⠠",
                "Italics Opening RTF Command in Braille":r"⠸⠡⠊['⠀']?",
                "Italics Closing RTF Command in Braille":r"⠸⠡⠊⠼⠚['⠀']?",
                "Caps Opening RTF Command in Braille":r"⠸⠡⠉⠁⠏⠎['⠀']?",
                "Caps Closing RTF Command in Braille":r"⠸⠡⠉⠁⠏⠎⠼⠚['⠀']?",
                "Bold Opening RTF Command in Braille":r"⠸⠡⠃['⠀']?",
                "Bold Closing RTF Command in Braille":r"⠸⠡⠃⠼⠚['⠀']?",
                "Underline Opening RTF Command in Braille":r"⠸⠡⠥⠇['⠀']?",
                "Underline Closing RTF Command in Braille":r"⠸⠡⠥⠇⠼⠚['⠀']?",
                "Smallcaps Opening RTF Command in Braille":r"⠸⠡⠎⠉⠁⠏⠎['⠀']?",
                "Smallcaps Closing RTF Command in Braille":r"⠸⠡⠎⠉⠁⠏⠎⠼⠚['⠀']?",
                "Numeric Fraction Line":["⠌", "/"], 
                "Decimal Point Character":["⠲", "."], 
                "Thousandths Separator Character":["⠂", ","],
                "Character List":
                    [["⠁", "a"], ["⠃", "b"], ["⠉", "c"], ["⠙", "d"], ["⠑", "e"], ["⠋", "f"], ["⠛", "g"], 
                    ["⠓", "h"], ["⠊", "i"], ["⠚", "j"], ["⠅", "k"], ["⠇", "l"], ["⠍", "m"], ["⠝", "n"], 
                    ["⠕", "o"], ["⠏", "p"], ["⠟", "q"], ["⠗", "r"], ["⠎", "s"], ["⠞", "t"], ["⠥", "u"], 
                    ["⠧", "v"], ["⠺", "w"], ["⠭", "x"], ["⠽", "y"], ["⠵", "z"], ["⠂", ","], ["⠲", "."], 
                    ["⠦", "?"], ["⠖", "!"], ["⠄", "’"], ["⠤", "-"], ["⠒", ":"], ["⠆", ";"], ["⠶", "'"], 
                    ["⠶⠶", '"'], ["⠐⠠⠤", "—"], ["⠲⠲⠲", "…"], ["⠨⠣", "["], ["⠨⠜", "]"], ["⠈⠨⠣", "["], 
                    ["⠈⠨⠜", "]"], ["⠠⠨⠣", "["], ["⠠⠨⠜", "]"], ["⠠⠐⠣", "("], ["⠠⠐⠜", ")"], ["⠐⠣", "("], 
                    ["⠐⠜", ")"], ["⠸⠣", "{"], ["⠸⠜", "}"], ["⠠⠸⠣", "{"], ["⠠⠸⠜", "}"], ["⠈⠠⠹", "†"], 
                    ["⠈⠠⠻", "‡"], ["⠐⠖", "+"], ["⠐⠤", "-"], ["⠐⠦", "✕"], ["⠐⠲", "⋅"], ["⠐⠌", "÷"], 
                    ["⠈⠜", ">"], ["⠈⠣", "<"], ["⠐⠶", "="], ["⠈⠉", "¢"], ["⠈⠎", "$"], ["⠈⠑", "€"], 
                    ["⠈⠇", "£"], ["⠨⠴", "%"], ["⠘⠚", "°"], ["⠸⠹", "#"], ["⠈⠯", "&"], ["⠘⠉", "©"], 
                    ["⠘⠞", "™"], ["⠸⠲", "•"], ["⠈⠁", "@"], ["⠐⠔", "*"], ["⠠⠤", "—"], ["⠸⠌", "/"], 
                    ["⠸⠡", r"\\"], ["⠠⠦", "‘"], ["⠠⠴", "’"], ["⠈⠔", "∼"], ["⠐⠂", "〃"], ["⠘⠦", "“"], 
                    ["⠘⠴", "”"], ["⠘⠏", "¶"], ["⠘⠗", "®"], ["⠘⠎", "§"], ["⠨⠤", "_"], ["⠸⠦", "«"], 
                    ["⠸⠴", "»"], ["⠈⠽", "¥"], ["⠘⠰⠖", "¡"], ["⠘⠰⠦", "¿"], ["⠨⠍", "μ"], ["⠸⠖", "±"]] 
            }
        }
        #The "default_braille_json_dictionary" variable will hold the 
        #nested dictionary of default extended grade I English Braille data.  
        
        #The extended grade I Braille mode features an expanded set of Braille characters
        #(["⠯", "and"], ["⠿", "for"], ["⠷", "of"], ["⠮", "the"], ["⠾", "with"], ["⠣", "gh"],
        #["⠫", "ed"], ["⠻", "er"], ["⠪", "ow"], ["⠜", "ar"], ["⠬", "ing"], ["⠔", "in"], 
        #["⠢", "en"], ["⠡", "ch"], ["⠩", "sh"], ["⠹", "th"], ["⠱", "wh"], ["⠳", "ou"], 
        #["⠌", "st"]), which must all be used exclusively as groupsigns, except for 
        #'["⠯", "and"], ["⠿", "for"], ["⠷", "of"], ["⠮", "the"], ["⠾", "with"]', which 
        #may be used both as groupsigns and wordsigns.
        extended_grade_I_braille_mode_string = "Extended Grade I Braille Mode"
        extended_grade_I_braille_mode_json_dictionary_path = os.path.join(cwd, extended_grade_I_braille_mode_string + ".json")
        
        extended_grade_I_braille_mode_default_json_dictionary = {
            "English": 
            {
                "Line Break RTF Command in Braille":"⠸⠡⠇⠔⠑['⠀']?",
                "Paragraph Break RTF Command in Braille":"⠸⠡⠏⠜['⠀']?",
                "Page Break RTF Command in Braille":"⠸⠡⠏⠁⠛⠑['⠀']?",
                "Section Break RTF Command in Braille":"⠸⠡⠎⠃⠅⠏⠁⠛⠑['⠀']?",
                "Subscript RTF Command in Braille":"⠸⠡⠎⠥⠃['⠀']?",
                "Superscript RTF Command in Braille":"⠸⠡⠎⠥⠏⠻['⠀']?",
                "Tab RTF Command in Braille":"⠸⠡⠞⠁⠃['⠀']?",
                "Left Alignment RTF Command in Braille":"⠸⠡⠟⠇['⠀']?",
                "Right Alignment RTF Command in Braille":"⠸⠡⠟⠗['⠀']?",
                "Centered Alignment RTF Command in Braille":"⠸⠡⠟⠉['⠀']?",
                "Justified Alignment RTF Command in Braille":"⠸⠡⠟⠚['⠀']?",
                "Do Not Split This Paragraph RTF Command in Braille":"⠸⠡⠅⠑⠑⠏⠝['⠀']?", 
                "Typos Braille Designator":"⠿⠿",
                "Uppercase Prefix":"⠠",
                "Italics Opening RTF Command in Braille":r"⠸⠡⠊['⠀']?",
                "Italics Closing RTF Command in Braille":r"⠸⠡⠊⠼⠚['⠀']?",
                "Caps Opening RTF Command in Braille":r"⠸⠡⠉⠁⠏⠎['⠀']?",
                "Caps Closing RTF Command in Braille":r"⠸⠡⠉⠁⠏⠎⠼⠚['⠀']?",
                "Bold Opening RTF Command in Braille":r"⠸⠡⠃['⠀']?",
                "Bold Closing RTF Command in Braille":r"⠸⠡⠃⠼⠚['⠀']?",
                "Underline Opening RTF Command in Braille":r"⠸⠡⠥⠇['⠀']?",
                "Underline Closing RTF Command in Braille":r"⠸⠡⠥⠇⠼⠚['⠀']?",
                "Smallcaps Opening RTF Command in Braille":r"⠸⠡⠎⠉⠁⠏⠎['⠀']?",
                "Smallcaps Closing RTF Command in Braille":r"⠸⠡⠎⠉⠁⠏⠎⠼⠚['⠀']?",
                "Numeric Fraction Line":["⠌", "/"], 
                "Decimal Point Character":["⠲", "."], 
                "Thousandths Separator Character":["⠂", ","],
                "Character List":
                    [["⠁", "a"], ["⠃", "b"], ["⠉", "c"], ["⠙", "d"], ["⠑", "e"], ["⠋", "f"], ["⠛", "g"], 
                    ["⠓", "h"], ["⠊", "i"], ["⠚", "j"], ["⠅", "k"], ["⠇", "l"], ["⠍", "m"], ["⠝", "n"], 
                    ["⠕", "o"], ["⠏", "p"], ["⠟", "q"], ["⠗", "r"], ["⠎", "s"], ["⠞", "t"], ["⠥", "u"], 
                    ["⠧", "v"], ["⠺", "w"], ["⠭", "x"], ["⠽", "y"], ["⠵", "z"], ["⠂", ","], ["⠲", "."], 
                    ["⠦", "?"], ["⠖", "!"], ["⠄", "’"], ["⠤", "-"], ["⠒", ":"], ["⠆", ";"], ["⠶", "'"], 
                    ["⠶⠶", '"'], ["⠐⠠⠤", "—"], ["⠲⠲⠲", "…"], ["⠨⠣", "["], ["⠨⠜", "]"], ["⠈⠨⠣", "["], 
                    ["⠈⠨⠜", "]"], ["⠠⠨⠣", "["], ["⠠⠨⠜", "]"], ["⠠⠐⠣", "("], ["⠠⠐⠜", ")"], ["⠐⠣", "("], 
                    ["⠐⠜", ")"], ["⠸⠣", "{"], ["⠸⠜", "}"], ["⠠⠸⠣", "{"], ["⠠⠸⠜", "}"], ["⠈⠠⠹", "†"], 
                    ["⠈⠠⠻", "‡"], ["⠐⠖", "+"], ["⠐⠤", "-"], ["⠐⠦", "✕"], ["⠐⠲", "⋅"], ["⠐⠌", "÷"], 
                    ["⠈⠜", ">"], ["⠈⠣", "<"], ["⠐⠶", "="], ["⠈⠉", "¢"], ["⠈⠎", "$"], ["⠈⠑", "€"], 
                    ["⠈⠇", "£"], ["⠨⠴", "%"], ["⠘⠚", "°"], ["⠸⠹", "#"], ["⠈⠯", "&"], ["⠘⠉", "©"], 
                    ["⠘⠞", "™"], ["⠸⠲", "•"], ["⠈⠁", "@"], ["⠐⠔", "*"], ["⠠⠤", "—"], ["⠸⠌", "/"], 
                    ["⠸⠡", r"\\"], ["⠠⠦", "‘"], ["⠠⠴", "’"], ["⠈⠔", "∼"], ["⠐⠂", "〃"], ["⠘⠦", "“"], 
                    ["⠘⠴", "”"], ["⠘⠏", "¶"], ["⠘⠗", "®"], ["⠘⠎", "§"], ["⠨⠤", "_"], ["⠸⠦", "«"], 
                    ["⠸⠴", "»"], ["⠈⠽", "¥"], ["⠘⠰⠖", "¡"], ["⠘⠰⠦", "¿"], ["⠨⠍", "μ"], ["⠸⠖", "±"],
                    ["⠯", "and"], ["⠿", "for"], ["⠷", "of"], ["⠮", "the"], ["⠾", "with"], ["⠣", "gh"],
                    ["⠫", "ed"], ["⠻", "er"], ["⠪", "ow"], ["⠜", "ar"], ["⠬", "ing"], ["⠔", "in"], 
                    ["⠢", "en"], ["⠡", "ch"], ["⠩", "sh"], ["⠹", "th"], ["⠱", "wh"], ["⠳", "ou"], 
                    ["⠌", "st"]] 
            }
        }  

        #The "default_braille_json_dictionary" variable will hold the 
        #nested dictionary of coding mode Braille data.
        
        #The Coding Mode Braille JSON file will contain the basic alphanumerical Braille characters,
        #in addition to just about every character that may be needed to code. The extension may be 
        #specified under the "Code File Extension" JSON key, with the default being a Python file ("py").
        #The number of spaces that will replace the tab Braille characters is stored under the
        #"Number of Spaces for Tabs" JSON key.
        
        #Importantly, should you change the values of "New Line Braille Character" or 
        #"Tab Braille Character", the new line Braille character should not be found 
        #within the tab Braille character, or else instances of the former 
        #in the latter would automatically be changed to carriage returns 
        #(r"\n"), as the code deals with line breaks before tabs. This 
        #won't happen with the default values though, as they are 
        #both one caracter long and different:
        #    "New Line Braille Character":"⠸"
        #    "Tab Braille Character":"⠳"
        
        #Here is a list of all the default characters included in the Coding Mode Braille JSON file:
        # ["⠁", "a"], ["⠃", "b"], ["⠉", "c"], ["⠙", "d"], ["⠑", "e"], ["⠋", "f"], ["⠛", "g"], 
        # ["⠓", "h"], ["⠊", "i"], ["⠚", "j"], ["⠅", "k"], ["⠇", "l"], ["⠍", "m"], ["⠝", "n"], 
        # ["⠕", "o"], ["⠏", "p"], ["⠟", "q"], ["⠗", "r"], ["⠎", "s"], ["⠞", "t"], ["⠥", "u"], 
        # ["⠧", "v"], ["⠺", "w"], ["⠭", "x"], ["⠽", "y"], ["⠵", "z"], ["⠂", ","], ["⠲", "."], 
        # ["⠦", "?"], ["⠖", "!"], ["⠤", "-"], ["⠒", ":"], ["⠆", ";"], ["⠶", "="], ["⠹", "+"], 
        # ["⠐", "*"], ["⠔", "%"], ["⠯", "&"], ["⠱", "$"], ["⠻", "#"], ["⠐⠪", "<"], ["⠐⠕", ">"],
        # ["⠌", "/"], ["⠡", r"\\"], ["⠩", "^"], ["⠨", "|"], ["⠨⠣", "["], ["⠨⠜", "]"], ["⠈⠨⠣", "["], 
        # ["⠈⠨⠜", "]"], ["⠠⠨⠣", "["], ["⠠⠨⠜", "]"], ["⠠⠐⠣", "("], ["⠠⠐⠜", ")"], ["⠐⠣", "("], 
        # ["⠐⠜", ")"], ["⠸⠣", "{"], ["⠸⠜", "}"], ["⠠⠸⠣", "{"], ["⠠⠸⠜", "}"], ["⠄", "'"], 
        # ["⠴", '"'], ["⠢", "`"], ["⠈", "@"], ["⠬", "~"], ["⠤⠤", "_"]
        coding_braille_mode_string = "Coding Braille Mode"
        coding_braille_mode_json_dictionary_path = os.path.join(cwd, coding_braille_mode_string + ".json")
        
        #The default number of spaces that Braille tab characters 
        #will be replaced by in the coding Braille mode is set to 4.
        default_number_of_spaces_for_tabs = 4
        
        coding_braille_mode_default_json_dictionary = {
            "Coding Braille":
            {
                "Code File Extension":"py",
                "New Line Braille Character":"⠸",
                "Tab Braille Character":"⠳",
                "Number of Spaces for Tabs":4,
                "Typos Braille Designator":"⠿⠿",
                "Uppercase Prefix":"⠠",
                "Numeric Fraction Line":["⠌", "/"], 
                "Decimal Point Character":["⠲", "."],
                "Character List":
                    [["⠁", "a"], ["⠃", "b"], ["⠉", "c"], ["⠙", "d"], ["⠑", "e"], ["⠋", "f"], ["⠛", "g"], 
                    ["⠓", "h"], ["⠊", "i"], ["⠚", "j"], ["⠅", "k"], ["⠇", "l"], ["⠍", "m"], ["⠝", "n"], 
                    ["⠕", "o"], ["⠏", "p"], ["⠟", "q"], ["⠗", "r"], ["⠎", "s"], ["⠞", "t"], ["⠥", "u"], 
                    ["⠧", "v"], ["⠺", "w"], ["⠭", "x"], ["⠽", "y"], ["⠵", "z"], ["⠂", ","], ["⠲", "."], 
                    ["⠦", "?"], ["⠖", "!"], ["⠤", "-"], ["⠒", ":"], ["⠆", ";"], ["⠶", "="], ["⠹", "+"], 
                    ["⠐", "*"], ["⠔", "%"], ["⠯", "&"], ["⠱", "$"], ["⠻", "#"], ["⠐⠪", "<"], ["⠐⠕", ">"],
                    ["⠌", "/"], ["⠡", r"\\"], ["⠩", "^"], ["⠨", "|"], ["⠨⠣", "["], ["⠨⠜", "]"], ["⠈⠨⠣", "["], 
                    ["⠈⠨⠜", "]"], ["⠠⠨⠣", "["], ["⠠⠨⠜", "]"], ["⠠⠐⠣", "("], ["⠠⠐⠜", ")"], ["⠐⠣", "("], 
                    ["⠐⠜", ")"], ["⠸⠣", "{"], ["⠸⠜", "}"], ["⠠⠸⠣", "{"], ["⠠⠸⠜", "}"], ["⠄", "'"], 
                    ["⠴", '"'], ["⠢", "`"], ["⠈", "@"], ["⠬", "~"], ["⠤⠤", "_"]]      
            }
        }
        
        #The user will chose the Braille mode using the numbers 1-3, which will be used 
        #as keys to access the "dict_of_coding_mode_number_keys_to_coding_mode_string_values"
        #dictionary and retrieve the corresponding Braile mode's label string.
        dict_of_coding_mode_number_keys_to_coding_mode_string_values = {1:grade_I_braille_mode_string, 2:extended_grade_I_braille_mode_string, 3:coding_braille_mode_string}

        us_letter_format_string = "US Letter"
        a4_format_string = "A4"
        #The user will chose the page format using the numbers 1 or 2, which will be used 
        #as keys to access the "dict_of_a4_us_letter_format_number_keys_to_string_values"
        #dictionary and retrieve the corresponding Braile mode's label string, where 
        #"US Letter" maps to the key 1 and "A4" to 2.
        dict_of_a4_us_letter_format_number_keys_to_string_values = {1:us_letter_format_string, 2:a4_format_string}

        #The user will chose the OCR output file format using the numbers 1 ("RTF") or 2 ("TXT"), which 
        #will be used as keys to access the "dict_of_ocr_output_file_format_number_keys_to_string_values"
        #dictionary and retrieve the corresponding file format string.
        dict_of_ocr_output_file_format_number_keys_to_string_values = {1:"RTF", 2:"TXT"}

        #SCAN PROCESSING SETTINGS
        dpi_setting_comment_string = f"The 'Scan Resolution in DPI', with possible values of 100 and above, corresponds to the resolution, in dots per inch (DPI), of the scanned scoresheet JPEG files located in the '{scans_folder_name}' subfolder. A scan resolution of 200 DPI gives small file sizes and works reasonably well in terms of accuracy (default setting: 200)."
        number_of_standard_deviations_for_detecting_dots_comment_string = "The 'Braille Dot Detection Multiplier' is used to calculate a grayscale threshold value that will allow to detect if there is a dot in a given Braille cell subcell. It will determine the number of standard deviations (the number needs to above zero and may contain decimals) that will be subtracted from the mean grayscale value of all pixels within every subcell of the blank Braille grid page scan. If a given subcell average grayscale value in your written Braille scans falls below (is darker than) the following threshold, then it will be detected as a Braille dot in that subcell:  mean - 'Braille Dot Detection Multiplier' * standard deviation, assuming a normal distribution of pixel values, where the pixel values are distributed within about 3 standard deviations on either side of the mean. A value of 'Braille Dot Detection Multiplier' of zero will give the mean as a threshold, while increasingly large positive values will select for darker and darker subcells for dot detection (default setting: 20.0)."
        brightness_level_comment_string = "The 'Brightness Level' corresponds to the extent to which the R, G and B values (each between 0 and 255) will be lightened or darkened (for negative brightness values). This can be useful to bleach out residual smudges on the page from erasing pencil marks (default setting: 20)."
        contrast_level_comment_string = "The 'Contrast Level' setting will adjust the contrast level of the JPEG scan images, with a contrast level of one resulting in no changes, a value less than one and greater than zero decreasing the contrast, and a value above one increasing the contrast (default setting: 1.0, or no changes)."
        paper_color_filter_threshold_comment_string = "The 'Paper Color Filter Threshold', with possible values spanning from 0 to 255, inclusively, will determine the R, G and B value cutoff point above which the pixels on the brightness- and contrast-adjusted image will be set to 255, with the other pixels remaining the same. For example, a threshold of 245 would set all the R, G and B pixel values lighter than it (greater than 245) to 255 and the other R, G and B pixel values would be unchanged (default setting: 255, or no changes)."
        ocr_output_file_format_comment_string = "The 'OCR Output File Format', with possible values of 'RTF' (Rich Text Format File) or 'TXT' (Regular Text File), will determine the file extension of the optical character recognition (OCR) output file (default setting: RTF)."
        auto_collate_mode_comment_string = "The 'Auto Collate Mode', when turned ON, will automatically collate double-sided pages that you have scanned in simplex mode (e.g., on an all-in-one printer's multi-page scanner that only scans one side at a time), retrieving the stack after scanning the right-hand pages and then scanning the left-hand pages without reordering them, with the scan file names then starting with 'back'. Should you have scanned the pages sequentially on a flatbed or duplex scanner, leave this setting to its default OFF value (default setting: False or OFF)."
        current_braille_mode_comment_string = f"The 'Current Braille Mode' setting, with possible values of 1 for {grade_I_braille_mode_string}, 2 for {extended_grade_I_braille_mode_string} or 3 for {coding_braille_mode_string}, will determine which correspondingly named Braille JSON file is used to transcribe the Braille into printed form. The first ('{grade_I_braille_mode_string}') and second ('{extended_grade_I_braille_mode_string}') modes are for writing normal text, with the latter including grade II characters that must all exclusively be used as groupsigns, except for ['⠯', 'and'], ['⠿', 'for'], ['⠷', 'of'], ['⠮', 'the'], ['⠾', 'with'], which may be used both as groupsigns and wordsigns. The third mode ('{coding_braille_mode_string}') is for generating code files. You are free to modify these JSON files should you be using another Braille version than Unified English Braille (UEB), and the code will let you know should there be any ambiguities in your modified JSON files that need to be addressed (default setting: 1, or '{grade_I_braille_mode_string}')."
        #BLANK BRAILLE CELL PDF DOCUMENT SETTINGS
        current_US_Letter_or_A4_format_string_comment_string = "The 'A4 or US Letter Format Selection' will indicate which paper format, A4 or US Letter, is to be used when generating the blank notebook pages PDF document and when processing your scans (default setting: US Letter)."
        braille_cell_line_pixel_width_comment_string = "The 'Braille Cell Line Pixel Width', with possible values of 1 or above, will determine the line width in pixels of the lines making up the Braille cells of the blank notebook pages PDF document, at a resolution of 300 dpi (default setting 3)."
        braille_cell_line_color_rgb_tuple_string_comment_string = "The 'Braille Cell Line RGB or Hex Code Color' will set the color of the lines of Braille cell grid of the PDF template. The color needs to either be specified as RGB values. It also helps with the dot detection to have the lines be rather light in color, so that your Braille dots may stand out more (e.g., '255, 0, 0' for red) or a hex code (e.g., 'ff0000' for red) (default setting: 225, 225, 225)."
        do_write_page_numbers_comment_string = "The 'Print Page Numbers Mode', when turned on, will include page numbers in the lower outer corners of the blank notebook pages PDF document (default setting: True, or ON)." 
        page_numbers_text_color_rgb_tuple_string_comment_string = "The 'Page Numbers Font RGB or Hex Code Color' will set the color of the page numbers that will be written in the lower outer corners of the blank notebook pages PDF document generated by the code. The color needs to either be specified as RGB values (e.g., '255, 0, 0' for red) or a hex code (e.g., 'ff0000' for red) (default setting: 125, 125, 125)."
        page_numbers_font_size_comment_string = "The 'Page Numbers Font Size', with possible values of 1 or above, will determine the font size in pixels of the page numbers that will be written in the lower outer corners of the blank notebook pages PDF document generated by the code (default setting: 60)."
        number_of_pages_comment_string = "The 'Total Number of Notebook Pages to Generate', with possible values of 1 or above, represents the total number of Braille cell grid pages that will be present within the blank notebook pages PDF document generated by the code (default setting: 100)."
        starting_page_number_comment_string = "The 'Notebook Starting Page Number', with possible values of 1 or above, indicates the page number of the first page of the blank notebook pages PDF document generated by the code. It is recommended to choose an odd number, as the first page generated in the PDF document will be a right-handed page (default setting: 1)."
        generate_notebook_pages_in_duplex_mode_comment_string = "The 'Generate Notebook Pages in Duplex Mode' setting will determine whether or not the blank notebook pages will be generated in duplex printing mode, with the gutter margin mirrored between odd and even pages. If it is set to OFF (False), then the gutter margins (0.75 inches to allow for the perforation of the notebook pages) will only be on the left-hand side of the pages, as the pages would then be printed single-sided (default setting: True, or ON)."
        pdf_quality_percentage_comment_string = "The 'PDF Document JPEG Image Quality Percentage', with possible values between 1 and 100, will determine the quality of the compressed JPEG page images embedded in the blank notebook pages PDF document (default value: 75)."
     
        default_body_font_size_half_points = 24
        default_headings_font_size_half_points = 36
        #Here are the different parts making up the RTF prolog text 
        #(Please refer to the following excellent reference on RTF, "RTF Pocket Guide",
        #by Sean M. Burke, published by O'Reilly in 2003 for more details):
        #1- "{\rtf1" (required) : indicates that the RTF document is in the version 1, 
        #which is the only ever released version.
        #2- "\ansi" (required) : describes the character set for the RTF file.
        #3- "\deff0" (required) : sets the default font as the font number zero in the font table (f0).
        #4- "\fonttbl" (required) : lists all of the fonts used in the document. 
        #Each separate font entry must end with a semicolon before the closing curly bracket.
        #5- "\stylesheet" (required) : lists all of the character ("\csN") and paragraph ("\sN") styles,
        #with "N" representing the style number.
        
        #When modifying the character styles ("\csN", where N is the index of the character style) 
        #of the RTF prolog text file "rtf_prolog.txt", it is important to keep them numbered as such:
        #\cs4: Italics Character Style
        #\cs5: Caps Character Style
        #\cs6: Bold Character Style
        #\cs7: Underline Character Style
        #\cs8: Script Braille Formatting Indicator Character Style
        #\cs9: Smallcaps Character Style
        
        #Also, you must avoid including spaces between any formatting commands and you need to include 
        #a space after your last formatting command, as in the following example:

        #{\*\cs4\additive\f0\fs{default_body_font_size_half_points}\i \sbasedon3 Italics Character Style;}
        
        #The reason for this is that the code procedurally extracts all of the formatting information 
        #from these styles when applying character style information.
        
        #**IMPORTANT**: Make sure to indent the prolog with tabs "\t" and not with spaces, 
        #as any spaces in the indentations will be retained at the very start of your document.
        default_rtf_prolog_text = f"""{{\\rtf1\\ansi\\deff0
{{\\fonttbl
\t{{\\f0\\froman Times;}}{{\\f1\\fswiss Arial;}}{{\\f2\\modern Lucida Console;}}
}}
{{\\stylesheet 
\t{{\\s0\\ql\\f0\\fs{default_body_font_size_half_points} Default Left-Aligned Body Text Paragraph Style;}}
\t{{\\s1\\qc\\f0\\fs{default_body_font_size_half_points} \\sbasedon0 Centered Body Text Paragraph Style;}}
\t{{\\s2\\qr\\f0\\fs{default_body_font_size_half_points} \\sbasedon0 Right-Aligned Body Text Paragraph Style;}}
\t{{\\s3\\qj\\f0\\fs{default_body_font_size_half_points} \\sbasedon0 Justified Body Text Paragraph Style;}}
\t{{\\*\\cs3\\f0\\fs{default_body_font_size_half_points} Default Character Style;}}
\t{{\\*\\cs4\\additive\\f0\\i \\sbasedon3 Italics Character Style;}}
\t{{\\*\\cs5\\additive\\f0\\caps \\sbasedon3 Caps Character Style;}}
\t{{\\*\\cs6\\additive\\f0\\b \\sbasedon3 Bold Character Style;}}
\t{{\\*\\cs7\\additive\\f0\\ul \\sbasedon3 Underline Character Style;}}
\t{{\\*\\cs8\\additive\\f0\\fs{default_headings_font_size_half_points}\\b Heading Character Style;}}
\t{{\\*\\cs9\\additive\\f0\\scaps \\sbasedon3 Small Caps Character Style;}}
\t{{\\*\\cs10\\additive\\f2 \\sbasedon3 Monospace Character Style;}}
}}
\\plain\\fs{default_body_font_size_half_points}\\widowctrl\\hyphauto\\ftnbj """
        
        rtf_prolog_file_name = "rtf_prolog.txt"
        if not os.path.exists(rtf_prolog_file_name):
            with open(rtf_prolog_file_name, "w", encoding="utf-8") as f:
                f.write(default_rtf_prolog_text)
     
        main()

    except Exception as e:
        #The function "get_terminal_dimensions()" will return the number of columns 
        #and rows in the console, to allow to properly format the text and dividers.
        columns, lines = get_terminal_dimensions()
        troubleshooting_step_1_string = textwrap.fill("1. Please manually back up 'settings.json' if you need to salvage your user settings.", width=columns)
        troubleshooting_step_2_string = textwrap.fill("2. Once backed up, you can delete the original copy of 'settings.json' in the root folder to reset to the default settings and launch the app again.", width=columns)

        print("\n" + "=" * columns)
        print("CRITICAL ERRROR ENCOUNTERED")
        print("\nDetails:", e)
        print("\n" + "=" * columns)

        print("\nTroubleshooting Steps:\n")
        print(troubleshooting_step_1_string)
        print(troubleshooting_step_2_string)

        #The function "write_entry_in_error_log()" will write 
        #the full technical traceback error to the error log.
        write_entry_in_error_log()

        #Exit with error code
        sys.exit(1)