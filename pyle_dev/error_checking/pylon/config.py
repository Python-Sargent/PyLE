from pylon.config.api import Configuration

def main():
    print("Begin testing module 'config' of package Pylon")
    try:
        new_config = Configuration("pyle_dev/error_checking/test.test")
        print("ID: " + new_config.id + ", serial type: " + new_config.filetype)
    except ValueError as error:
        print("ValueError: ", error)
    print("Error checking finished")

main()