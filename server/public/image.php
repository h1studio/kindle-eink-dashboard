<?php
declare(strict_types=1);
ini_set('display_errors', '0');
require_once dirname(__DIR__) . '/src/Endpoint.php';
\KindleEink\Endpoint::serve(false);
