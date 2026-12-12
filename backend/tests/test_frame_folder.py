"""La chiave di una cartella di frame: sempre barre in avanti, niente barre in coda, cosi' due
macchine la scrivono uguale (Nightly 48778550796, Issue #148)."""

from astrolog.spine import frame_folder


def test_a_folder_key_has_forward_slashes_and_no_trailing_ones():
    assert frame_folder.folder_key("D:\\Foto\\BOX\\", "/LUX/") == "D:/Foto/BOX/LUX"
    assert frame_folder.folder_key("/mnt/BOX/") == "/mnt/BOX"


def test_the_scan_keys_a_file_by_its_folder_without_the_db():
    assert frame_folder.key_of_path("D:\\Foto", "notte\\light\\a.fits") == "D:/Foto/notte/light"
    assert frame_folder.key_of_path("D:\\Foto", "a.fits") == "D:/Foto"
