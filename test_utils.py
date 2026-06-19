"""Unit tests for utils.py"""

import csv
import json
import os
import string
import tempfile
import unittest

from utils import (
    PASSWORD_CHARS,
    CSV_HEADER,
    COUNTRY_LOCALE_MAP,
    EMAIL_DOMAINS,
    generate_email,
    generate_password,
    get_faker_locale,
    load_settings,
    parse_proxy,
    save_account_to_csv,
    save_settings,
)


class TestGeneratePassword(unittest.TestCase):
    def test_default_length(self):
        pw = generate_password()
        self.assertEqual(len(pw), 14)

    def test_custom_length(self):
        pw = generate_password(20)
        self.assertEqual(len(pw), 20)

    def test_zero_length(self):
        self.assertEqual(generate_password(0), "")

    def test_negative_length(self):
        self.assertEqual(generate_password(-5), "")

    def test_all_chars_from_allowed_set(self):
        pw = generate_password(100)
        for ch in pw:
            self.assertIn(ch, PASSWORD_CHARS)

    def test_randomness(self):
        passwords = {generate_password() for _ in range(50)}
        self.assertGreater(len(passwords), 1, "Passwords should vary between calls")


class TestGenerateEmail(unittest.TestCase):
    def test_without_name(self):
        email = generate_email()
        self.assertIn("@", email)
        prefix, domain_part = email.split("@", 1)
        self.assertEqual(len(prefix), 8)
        self.assertTrue(prefix.isalpha())
        self.assertTrue(prefix.islower())

    def test_with_name(self):
        email = generate_email("John Doe")
        self.assertTrue(email.startswith("john.doe"))
        self.assertIn("@", email)

    def test_domain_is_valid(self):
        for _ in range(20):
            email = generate_email()
            domain = "@" + email.split("@")[1]
            self.assertIn(domain, EMAIL_DOMAINS)

    def test_with_name_has_numeric_suffix(self):
        email = generate_email("Alice")
        prefix = email.split("@")[0]
        # The prefix should end with digits
        trailing = prefix.replace("alice", "")
        self.assertTrue(trailing.isdigit())


class TestParseProxy(unittest.TestCase):
    def test_four_part_http(self):
        url, d = parse_proxy("1.2.3.4:8080:user:pass", "HTTP/HTTPS")
        self.assertEqual(url, "http://user:pass@1.2.3.4:8080")
        self.assertEqual(d["http"], url)
        self.assertEqual(d["https"], url)

    def test_four_part_socks5(self):
        url, d = parse_proxy("1.2.3.4:8080:user:pass", "SOCKS5")
        self.assertTrue(url.startswith("socks5://"))

    def test_two_part(self):
        url, d = parse_proxy("10.0.0.1:3128")
        self.assertEqual(url, "http://10.0.0.1:3128")

    def test_invalid_single_part(self):
        url, d = parse_proxy("garbage")
        self.assertIsNone(url)
        self.assertIsNone(d)

    def test_invalid_three_parts(self):
        url, d = parse_proxy("a:b:c")
        self.assertIsNone(url)
        self.assertIsNone(d)

    def test_whitespace_stripped(self):
        url, _ = parse_proxy("  1.2.3.4:8080  ")
        self.assertEqual(url, "http://1.2.3.4:8080")


class TestSaveLoadSettings(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.filepath = os.path.join(self.tmpdir, "config.json")

    def tearDown(self):
        if os.path.exists(self.filepath):
            os.remove(self.filepath)
        os.rmdir(self.tmpdir)

    def test_save_and_load_roundtrip(self):
        config = {"export_path": "/tmp", "max_threads": "5"}
        self.assertTrue(save_settings(config, self.filepath))
        loaded = load_settings(self.filepath)
        self.assertEqual(loaded, config)

    def test_load_nonexistent_file(self):
        self.assertIsNone(load_settings("/tmp/does_not_exist_xyz.json"))

    def test_load_corrupt_json(self):
        with open(self.filepath, "w") as f:
            f.write("{bad json")
        self.assertIsNone(load_settings(self.filepath))

    def test_save_creates_file(self):
        self.assertFalse(os.path.exists(self.filepath))
        save_settings({"key": "val"}, self.filepath)
        self.assertTrue(os.path.exists(self.filepath))

    def test_save_overwrites(self):
        save_settings({"a": 1}, self.filepath)
        save_settings({"b": 2}, self.filepath)
        loaded = load_settings(self.filepath)
        self.assertEqual(loaded, {"b": 2})


class TestSaveAccountToCSV(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.filepath = os.path.join(self.tmpdir, "accounts.csv")

    def tearDown(self):
        if os.path.exists(self.filepath):
            os.remove(self.filepath)
        os.rmdir(self.tmpdir)

    def test_creates_file_with_header(self):
        result = save_account_to_csv("Facebook", "John", "j@x.com", "pw", self.filepath)
        self.assertTrue(result)
        with open(self.filepath, "r") as f:
            reader = csv.reader(f)
            header = next(reader)
            self.assertEqual(header, CSV_HEADER)

    def test_appends_rows(self):
        save_account_to_csv("FB", "A", "a@x.com", "p1", self.filepath)
        save_account_to_csv("IG", "B", "b@x.com", "p2", self.filepath)
        with open(self.filepath, "r") as f:
            rows = list(csv.reader(f))
        # header + 2 data rows
        self.assertEqual(len(rows), 3)

    def test_returns_false_when_all_empty(self):
        result = save_account_to_csv("FB", "", "", "", self.filepath)
        self.assertFalse(result)
        self.assertFalse(os.path.exists(self.filepath))

    def test_allows_partial_data(self):
        result = save_account_to_csv("FB", "Name", "", "", self.filepath)
        self.assertTrue(result)

    def test_row_contains_correct_data(self):
        save_account_to_csv("TikTok", "Jane", "jane@x.com", "secret", self.filepath)
        with open(self.filepath, "r") as f:
            rows = list(csv.reader(f))
        data_row = rows[1]
        self.assertEqual(data_row[1], "TikTok")
        self.assertEqual(data_row[2], "Jane")
        self.assertEqual(data_row[3], "jane@x.com")
        self.assertEqual(data_row[4], "secret")


class TestGetFakerLocale(unittest.TestCase):
    def test_known_countries(self):
        for country, locale in COUNTRY_LOCALE_MAP.items():
            self.assertEqual(get_faker_locale(country), locale)

    def test_unknown_country_defaults_to_en_US(self):
        self.assertEqual(get_faker_locale("Japan"), "en_US")
        self.assertEqual(get_faker_locale(""), "en_US")
        self.assertEqual(get_faker_locale(None), "en_US")


if __name__ == "__main__":
    unittest.main()
