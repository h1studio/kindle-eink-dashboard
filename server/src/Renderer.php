<?php
declare(strict_types=1);

namespace KindleEink;

use InvalidArgumentException;
use RuntimeException;

/** Generic display-only JSON renderer. Never fetches network resources. */
final class Renderer
{
    public const SIZES = ['k4' => [600, 800], 'pw2' => [758, 1024], 'pw3' => [1072, 1448]];

    private static function keys(array $value, array $allowed): void
    {
        if (array_diff(array_keys($value), $allowed)) {
            throw new InvalidArgumentException('Unknown data fields.');
        }
    }

    private static function text(mixed $value, int $max): string
    {
        if (!is_string($value) || strlen($value) > $max ||
            preg_match('/[^\x20-\x7E]/', $value)) {
            throw new InvalidArgumentException('Use length-limited printable ASCII text.');
        }
        return $value;
    }

    public static function validate(array $data): array
    {
        self::keys($data, ['title', 'updated_at', 'metrics', 'table', 'footer', 'bottom_blank_px']);
        self::text($data['title'] ?? null, 26);
        self::text($data['updated_at'] ?? null, 26);
        self::text($data['footer'] ?? '', 48);
        $metrics = $data['metrics'] ?? null;
        if (!is_array($metrics) || !array_is_list($metrics) || count($metrics) < 1 || count($metrics) > 4) {
            throw new InvalidArgumentException('Provide one to four metrics.');
        }
        foreach ($metrics as $m) {
            if (!is_array($m)) throw new InvalidArgumentException('Invalid metric.');
            self::keys($m, ['label', 'value', 'detail']);
            self::text($m['label'] ?? null, 20);
            self::text($m['value'] ?? null, 12);
            self::text($m['detail'] ?? '', 26);
        }
        $table = $data['table'] ?? null;
        if (!is_array($table)) throw new InvalidArgumentException('Provide a table.');
        self::keys($table, ['headers', 'rows']);
        $headers = $table['headers'] ?? null;
        $rows = $table['rows'] ?? null;
        if (!is_array($headers) || !array_is_list($headers) || count($headers) < 1 || count($headers) > 3 ||
            !is_array($rows) || !array_is_list($rows) || count($rows) > 6) {
            throw new InvalidArgumentException('Invalid table dimensions.');
        }
        foreach ($headers as $h) self::text($h, 16);
        foreach ($rows as $row) {
            if (!is_array($row) || !array_is_list($row) || count($row) !== count($headers)) {
                throw new InvalidArgumentException('Table cells must match headers.');
            }
            foreach ($row as $cell) self::text($cell, 16);
        }
        $blank = $data['bottom_blank_px'] ?? 0;
        if (!is_int($blank) || $blank < 0 || $blank > 100) {
            throw new InvalidArgumentException('Invalid bottom band.');
        }
        return $data;
    }

    public static function load(string $path): array
    {
        if (!is_file($path) || is_link($path) || filesize($path) > 32768) {
            throw new RuntimeException('Data file unavailable.');
        }
        $data = json_decode(file_get_contents($path), true, 32, JSON_THROW_ON_ERROR);
        if (!is_array($data)) throw new InvalidArgumentException('Expected an object.');
        return self::validate($data);
    }

    private static function textAt(\GdImage $image, string $text, int $x, int $y, int $scale, int $width, int $ink): void
    {
        if ($text === '') return;
        $native = max(1, strlen($text) * imagefontwidth(5));
        $scale = min($scale, max(1, intdiv($width, $native)));
        $tile = imagecreatetruecolor($native, imagefontheight(5));
        $background = imagecolorat($image, 0, 0);
        imagefill($tile, 0, 0, $background);
        imagestring($tile, 5, 0, 0, $text, $ink);
        imagecopyresized($image, $tile, $x, $y, 0, 0,
            $native * $scale, imagefontheight(5) * $scale, $native, imagefontheight(5));
        imagedestroy($tile);
    }

    public static function render(array $data, string $device = 'k4', string $theme = 'light'): string
    {
        self::validate($data);
        if (!isset(self::SIZES[$device]) || !in_array($theme, ['light', 'dark'], true)) {
            throw new InvalidArgumentException('Unsupported device or theme.');
        }
        if (!extension_loaded('gd')) throw new RuntimeException('PHP GD required.');
        [$width, $height] = self::SIZES[$device];
        $im = imagecreatetruecolor($width, $height);
        $bg = $theme === 'light' ? 0xffffff : 0x000000;
        $fg = $theme === 'light' ? 0x000000 : 0xffffff;
        imagefill($im, 0, 0, $bg);
        $unit = $width / 600;
        $margin = (int) round(26 * $unit);
        $inner = $width - 2 * $margin;
        $small = max(1, (int) round($unit));
        $normal = max(1, (int) round(2 * $unit));
        self::textAt($im, $data['title'], $margin, $margin, $normal, $inner, $fg);
        self::textAt($im, 'Updated ' . $data['updated_at'], $margin, (int) round(82 * $unit), $small, $inner, $fg);
        imageline($im, $margin, (int) round(120 * $unit), $width - $margin, (int) round(120 * $unit), $fg);
        $col = intdiv($inner, 2);
        foreach ($data['metrics'] as $i => $metric) {
            $x = $margin + ($i % 2) * $col;
            $y = (int) round((152 + intdiv($i, 2) * 145) * $unit);
            self::textAt($im, $metric['label'], $x, $y, $small, $col - 10, $fg);
            self::textAt($im, $metric['value'], $x, $y + (int) round(32 * $unit), (int) round(4 * $unit), $col - 10, $fg);
            self::textAt($im, $metric['detail'] ?? '', $x, $y + (int) round(94 * $unit), $small, $col - 10, $fg);
        }
        $tableY = (int) round(450 * $unit);
        $cellWidth = intdiv($inner, count($data['table']['headers']));
        foreach (array_merge([$data['table']['headers']], $data['table']['rows']) as $i => $row) {
            $y = $tableY + $i * (int) round(28 * $unit);
            foreach ($row as $j => $cell) {
                self::textAt($im, $cell, $margin + $j * $cellWidth, $y, $small, $cellWidth - 8, $fg);
            }
        }
        $blank = $data['bottom_blank_px'] ?? 0;
        self::textAt($im, $data['footer'] ?? '', $margin, $height - $blank - (int) round(40 * $unit), $small, $inner, $fg);
        if ($blank > 0) imagefilledrectangle($im, 0, $height - $blank, $width - 1, $height - 1, 0xffffff);
        $raw = '';
        for ($y = 0; $y < $height; $y++) {
            $row = '';
            for ($x = 0; $x < $width; $x++) {
                $row .= chr(imagecolorat($im, $x, $y) & 255);
            }
            $raw .= "\0" . $row;
        }
        $chunk = static fn(string $type, string $value): string =>
            pack('N', strlen($value)) . $type . $value . pack('N', crc32($type . $value));
        $bytes = "\x89PNG\r\n\x1a\n"
            . $chunk('IHDR', pack('NNCCCCC', $width, $height, 8, 0, 0, 0, 0))
            . $chunk('IDAT', gzcompress($raw, 9))
            . $chunk('IEND', '');
        imagedestroy($im);
        return $bytes;
    }
}
