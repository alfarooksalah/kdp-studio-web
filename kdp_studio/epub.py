"""KDP Studio — EPUB checker (v1.7): review an eBook file the way
the interior/cover tools review a print PDF.

Stdlib only (zipfile + xml). An EPUB is a ZIP with a fixed layout:
a mimetype file first, META-INF/container.xml pointing at the OPF
package file, a manifest of every file, a spine in reading order,
and a table of contents (EPUB 3 nav or EPUB 2 NCX).

Each check returns {level, message} in the same style as
verify.check_interior — PASS/FAIL/WARN with a plain-language fix.
A PASS here means the file matches the EPUB rules we can check
locally. Amazon's and Apple's own validators are always the final
word.
"""
import os
import posixpath
import re
import zipfile
import xml.etree.ElementTree as ET

MAX_IMAGE_BYTES = 2 * 1024 * 1024      # warn above 2 MB per image
MAX_IMAGES_BYTES = 25 * 1024 * 1024    # warn above 25 MB of images total

_CONTAINER_NS = "urn:oasis:names:tc:opendocument:xmlns:container"
_OPF_NS = "http://www.idpf.org/2007/opf"
_DC_NS = "http://purl.org/dc/elements/1.1/"


def _local(tag):
    """Local name of an XML tag, ignoring its namespace."""
    return tag.rsplit("}", 1)[-1] if "}" in tag else tag


def _find_all(elem, name):
    return [c for c in elem.iter() if _local(c.tag) == name]


def _find_one(elem, name):
    found = _find_all(elem, name)
    return found[0] if found else None


def _resolve(base_dir, href):
    """Resolve a relative href against the OPF file's directory."""
    href = (href or "").split("#")[0].split("?")[0]
    if not href:
        return None
    joined = posixpath.normpath(posixpath.join(base_dir, href))
    return joined


def _is_absolute(href):
    href = (href or "").strip()
    return (href.startswith("/") or href.startswith("file:")
            or bool(re.match(r"^[A-Za-z]:[\\/]", href)))


def check_epub(path):
    """Check an .epub file. Returns a list of {level, message} dicts."""
    results = []

    def add(level, message):
        results.append({"level": level, "message": message})

    if not zipfile.is_zipfile(path):
        add("FAIL", "Not a valid ZIP file — an EPUB must be a ZIP "
                    "archive. Re-export it from your eBook tool.")
        return results
    try:
        zf = zipfile.ZipFile(path)
    except zipfile.BadZipFile:
        add("FAIL", "The ZIP archive is corrupt and cannot be opened. "
                    "Re-export the EPUB.")
        return results
    with zf:
        names = zf.namelist()
        bad = zf.testzip()
        if bad is not None:
            add("FAIL", f"Corrupt file inside the archive: {bad}. "
                        "Re-export the EPUB.")
            return results
        add("PASS", f"Valid ZIP archive ({len(names)} files inside).")

        # ---- mimetype: first file, stored (not compressed) ----
        info = zf.infolist()
        if not names or names[0] != "mimetype":
            add("FAIL", "The 'mimetype' file must be the FIRST file in "
                        "the ZIP. Re-export the EPUB with a proper tool.")
        else:
            if info[0].compress_type != zipfile.ZIP_STORED:
                add("FAIL", "The 'mimetype' file must be STORED "
                            "(uncompressed), not deflated. Re-export it.")
            else:
                try:
                    data = zf.read("mimetype")
                except KeyError:
                    data = b""
                if data != b"application/epub+zip":
                    add("FAIL", "The 'mimetype' file must contain exactly "
                                "'application/epub+zip'.")
                else:
                    add("PASS", "mimetype file is first, stored, and "
                                "correct ('application/epub+zip').")

        # ---- container.xml -> OPF ----
        opf_path = None
        opf_dir = ""
        if "META-INF/container.xml" not in names:
            add("FAIL", "META-INF/container.xml is missing — the reader "
                        "cannot find your book. Re-export the EPUB.")
            return results
        try:
            container = ET.fromstring(
                zf.read("META-INF/container.xml"))
        except ET.ParseError as e:
            add("FAIL", f"META-INF/container.xml is not valid XML ({e}). "
                        "Re-export the EPUB.")
            return results
        rootfile = _find_one(container, "rootfile")
        if rootfile is None:
            add("FAIL", "container.xml has no <rootfile> — the reader "
                        "cannot find your book. Re-export the EPUB.")
            return results
        opf_path = rootfile.get("full-path", "")
        media = rootfile.get("media-type", "")
        if media != "application/oebps-package+xml":
            add("FAIL", f"container.xml points at '{opf_path}' with "
                        f"media-type '{media}' — it must be "
                        "'application/oebps-package+xml'.")
            return results
        if opf_path not in names:
            add("FAIL", f"container.xml points at '{opf_path}', but that "
                        "file is not in the archive. Re-export the EPUB.")
            return results
        opf_dir = posixpath.dirname(opf_path)
        add("PASS", f"container.xml points at the package file "
                    f"'{opf_path}'.")

        # ---- OPF: package + metadata ----
        try:
            opf = ET.fromstring(zf.read(opf_path))
        except ET.ParseError as e:
            add("FAIL", f"The package file '{opf_path}' is not valid XML "
                        f"({e}). Re-export the EPUB.")
            return results
        if _local(opf.tag) != "package":
            add("FAIL", f"'{opf_path}' is not an OPF package file "
                        "(root element must be <package>).")
            return results
        uid_attr = opf.get("unique-identifier", "")
        if not uid_attr:
            add("FAIL", "The package has no unique-identifier attribute — "
                        "add one in your eBook tool.")
        metadata = _find_one(opf, "metadata")
        if metadata is None:
            add("FAIL", "The package has no <metadata> section — add "
                        "title, creator, language and identifier.")
            return results
        meta_problems = []
        title_el = _find_one(metadata, "title")
        if title_el is None or not (title_el.text or "").strip():
            meta_problems.append("title is missing")
        creator_el = _find_one(metadata, "creator")
        if creator_el is None or not (creator_el.text or "").strip():
            meta_problems.append("creator (author) is missing")
        lang_el = _find_one(metadata, "language")
        lang = (lang_el.text or "").strip() if lang_el is not None else ""
        if not lang:
            meta_problems.append("language is missing")
        elif not re.match(r"^[a-z]{2,3}(-[A-Z]{2})?$", lang):
            meta_problems.append(f"language '{lang}' does not look like "
                                 "a language code (e.g. 'en')")
        ident = None
        for el in _find_all(metadata, "identifier"):
            if el.get("id") == uid_attr:
                ident = (el.text or "").strip()
        if uid_attr and not ident:
            meta_problems.append(
                f"identifier '{uid_attr}' (the unique-identifier) is "
                "missing from the metadata")
        if not uid_attr:
            for el in _find_all(metadata, "identifier"):
                if (el.text or "").strip():
                    ident = (el.text or "").strip()
                    break
            if not ident:
                meta_problems.append("identifier is missing")
        if meta_problems:
            add("FAIL", "Metadata problems: " + "; ".join(meta_problems) +
                        ". Fix them in your eBook tool before upload.")
        else:
            add("PASS", "Metadata present: title, creator, language "
                        f"('{lang}'), identifier.")

        # ---- manifest ----
        manifest = _find_one(opf, "manifest")
        if manifest is None:
            add("FAIL", "The package has no <manifest> — the reader "
                        "cannot find your files. Re-export the EPUB.")
            return results
        items = {}  # id -> (href, media-type)
        for item in _find_all(manifest, "item"):
            iid = item.get("id", "")
            href = item.get("href", "")
            if iid:
                items[iid] = (href, item.get("media-type", ""),
                              item.get("properties", ""))
        # every archive file (except mimetype, container and the
        # package file itself — the OPF is never listed in its own
        # manifest) in the manifest?
        listed = {_resolve(opf_dir, href) for href, _mt, _p in items.values()}
        excluded = {"mimetype", "META-INF/container.xml", opf_path}
        unlisted = [n for n in names
                    if n not in excluded and n not in listed]
        if unlisted:
            add("FAIL", "Files in the archive but NOT in the manifest "
                        f"({len(unlisted)}): " + ", ".join(unlisted[:5]) +
                        ("..." if len(unlisted) > 5 else "") +
                        " — add them to the manifest or remove them.")
        else:
            add("PASS", f"Manifest lists all {len(items)} file(s) in "
                        "the archive.")
        # every manifest href exists?
        missing = [(iid, href) for iid, (href, _mt, _p) in items.items()
                   if _resolve(opf_dir, href) not in names]
        if missing:
            add("FAIL", "Manifest entries pointing at missing files: " +
                        ", ".join(f"{iid} -> {href}"
                                  for iid, href in missing[:5]) +
                        ("..." if len(missing) > 5 else "") +
                        " — fix the hrefs or add the files.")
        else:
            add("PASS", "Every manifest file exists in the archive.")

        # ---- spine ----
        spine = _find_one(opf, "spine")
        if spine is None:
            add("FAIL", "The package has no <spine> — the reading order "
                        "is undefined. Re-export the EPUB.")
            return results
        refs = [r.get("idref", "") for r in _find_all(spine, "itemref")]
        if not refs:
            add("FAIL", "The spine is empty — there is nothing to read. "
                        "Add your chapters to the spine.")
        else:
            bad_refs = [r for r in refs if r not in items]
            if bad_refs:
                add("FAIL", "Spine entries pointing at files that are "
                            "not in the manifest: " +
                            ", ".join(bad_refs[:5]) +
                            ("..." if len(bad_refs) > 5 else "") +
                            " — fix the spine or the manifest.")
            else:
                non_xhtml = [r for r in refs
                             if items[r][1] not in
                             ("application/xhtml+xml", "text/html")]
                if non_xhtml:
                    add("FAIL", "Spine entries that are not XHTML "
                                "documents: " + ", ".join(non_xhtml[:5]) +
                                " — the spine must list reading content.")
                else:
                    add("PASS", f"Spine OK: {len(refs)} document(s) in "
                                "reading order, all in the manifest.")

        # ---- XHTML well-formedness + image references ----
        xhtml_files = [(_resolve(opf_dir, href), iid)
                       for iid, (href, mt, _p) in items.items()
                       if mt in ("application/xhtml+xml", "text/html")]
        bad_xml = []
        img_missing = []
        img_total = 0
        img_big = []
        for path_in_zip, _iid in xhtml_files:
            if path_in_zip is None or path_in_zip not in names:
                continue
            try:
                tree = ET.fromstring(zf.read(path_in_zip))
            except ET.ParseError as e:
                bad_xml.append(f"{path_in_zip} ({e})")
                continue
            xdir = posixpath.dirname(path_in_zip)
            for img in _find_all(tree, "img"):
                src = img.get("src", "")
                if not src:
                    continue
                target = _resolve(xdir, src)
                if target is None or target not in names:
                    img_missing.append(f"{path_in_zip}: img '{src}'")
                else:
                    size = zf.getinfo(target).file_size
                    img_total += size
                    if size > MAX_IMAGE_BYTES:
                        img_big.append(f"{target} "
                                       f"({size / 1048576:.1f} MB)")
        if bad_xml:
            add("FAIL", "XHTML files that are not well-formed XML: " +
                        "; ".join(bad_xml[:3]) +
                        ("..." if len(bad_xml) > 3 else "") +
                        " — fix the markup in your eBook tool.")
        else:
            add("PASS", f"All {len(xhtml_files)} content document(s) "
                        "are well-formed XML.")
        if img_missing:
            add("FAIL", "Images referenced but missing from the archive: "
                        + "; ".join(img_missing[:5]) +
                        ("..." if len(img_missing) > 5 else "") +
                        " — add the images or fix the references.")
        elif img_total:
            if img_total > MAX_IMAGES_BYTES:
                add("WARN", f"Images total {img_total / 1048576:.1f} MB — "
                            "large eBooks are slow to download. Compress "
                            "the images.")
            elif img_big:
                add("WARN", "Very large image(s): " +
                            "; ".join(img_big[:3]) +
                            " — compress images over 2 MB.")
            else:
                add("PASS", f"All referenced images exist "
                            f"({img_total / 1024:.0f} KB total).")
        else:
            add("PASS", "No images referenced in the content documents.")

        # ---- table of contents: EPUB 3 nav or EPUB 2 NCX ----
        nav_href = None
        ncx_href = None
        for iid, (href, mt, props) in items.items():
            if "nav" in (props or "").split():
                nav_href = href
            if mt == "application/x-dtbncx+xml":
                ncx_href = href
        toc_ok = False
        if nav_href is not None:
            target = _resolve(opf_dir, nav_href)
            if target is None or target not in names:
                add("FAIL", f"The nav document '{nav_href}' is listed "
                            "but missing from the archive.")
            else:
                try:
                    nav = ET.fromstring(zf.read(target))
                    ndir = posixpath.dirname(target)
                    bad_links = []
                    for a in _find_all(nav, "a"):
                        href = a.get("href", "")
                        if not href:
                            continue
                        t = _resolve(ndir, href)
                        if t is None or t not in names:
                            bad_links.append(href)
                    if bad_links:
                        add("FAIL", "Nav table of contents links to "
                                    "missing files: " +
                                    ", ".join(bad_links[:5]) +
                                    ("..." if len(bad_links) > 5 else ""))
                    else:
                        add("PASS", "EPUB 3 nav table of contents present "
                                    "and every link points at a real file.")
                        toc_ok = True
                except ET.ParseError as e:
                    add("FAIL", f"The nav document '{nav_href}' is not "
                                f"valid XML ({e}).")
        elif ncx_href is not None:
            target = _resolve(opf_dir, ncx_href)
            if target is None or target not in names:
                add("FAIL", f"The NCX file '{ncx_href}' is listed but "
                            "missing from the archive.")
            else:
                try:
                    ncx = ET.fromstring(zf.read(target))
                    ndir = posixpath.dirname(target)
                    bad_links = []
                    for el in _find_all(ncx, "content"):
                        src = el.get("src", "")
                        if not src:
                            continue
                        t = _resolve(ndir, src)
                        if t is None or t not in names:
                            bad_links.append(src)
                    if bad_links:
                        add("FAIL", "NCX table of contents links to "
                                    "missing files: " +
                                    ", ".join(bad_links[:5]) +
                                    ("..." if len(bad_links) > 5 else ""))
                    else:
                        add("PASS", "EPUB 2 NCX table of contents present "
                                    "and every link points at a real file.")
                        toc_ok = True
                except ET.ParseError as e:
                    add("FAIL", f"The NCX file '{ncx_href}' is not valid "
                                f"XML ({e}).")
        if not toc_ok and nav_href is None and ncx_href is None:
            add("FAIL", "No table of contents found — add an EPUB 3 nav "
                        "document or an EPUB 2 NCX file, or readers "
                        "cannot navigate your book.")

        # ---- no absolute filesystem paths ----
        absolute = []
        for iid, (href, _mt, _p) in items.items():
            if _is_absolute(href):
                absolute.append(f"manifest {iid}: '{href}'")
        for path_in_zip, _iid in xhtml_files:
            if path_in_zip is None or path_in_zip not in names:
                continue
            try:
                tree = ET.fromstring(zf.read(path_in_zip))
            except ET.ParseError:
                continue
            for el in tree.iter():
                for attr in ("src", "href"):
                    val = el.get(attr, "")
                    if _is_absolute(val):
                        absolute.append(
                            f"{path_in_zip}: {attr}='{val}'")
        if absolute:
            add("FAIL", "Absolute filesystem paths inside the book "
                        "(EPUB links must be relative): " +
                        "; ".join(absolute[:5]) +
                        ("..." if len(absolute) > 5 else ""))
        else:
            add("PASS", "No absolute filesystem paths inside the book.")
    return results


def check_epub_summary(path):
    """(results, fails, warns) for one EPUB file."""
    results = check_epub(path)
    fails = sum(1 for r in results if r["level"] == "FAIL")
    warns = sum(1 for r in results if r["level"] == "WARN")
    return results, fails, warns
