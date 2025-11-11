"use client";

import React, { useState, useEffect, useRef } from 'react';
import { Link, useNavigate } from '@tanstack/react-router';
import { useAuth } from '@/contexts/AuthContext';
import { useConfigs } from '@/contexts/configs';
import { Settings } from 'lucide-react';
import { UserMenu } from '@/components/auth';

const AnimatedNavLink = ({ to, children }: { to: string; children: React.ReactNode }) => {
    const defaultTextColor = 'text-gray-700 dark:text-gray-300';
    const hoverTextColor = 'text-gray-900 dark:text-white';
    const textSizeClass = 'text-sm';

    return (
        <Link
            to={to}
            className={`group relative inline-block overflow-hidden h-5 flex items-center ${textSizeClass}`}
        >
            <div className="flex flex-col transition-transform duration-400 ease-out transform group-hover:-translate-y-1/2">
                <span className={defaultTextColor}>{children}</span>
                <span className={hoverTextColor}>{children}</span>
            </div>
        </Link>
    );
};

interface MiniNavbarProps {
    middle?: React.ReactNode;
    right?: React.ReactNode;
}

export function MiniNavbar({ middle, right }: MiniNavbarProps = {}) {
    const [isOpen, setIsOpen] = useState(false);
    const [headerShapeClass, setHeaderShapeClass] = useState('rounded-full');
    const shapeTimeoutRef = useRef<NodeJS.Timeout | null>(null);
    const navigate = useNavigate();
    const { user, loading: authLoading } = useAuth();
    const { setShowSettingsDialog } = useConfigs();

    const toggleMenu = () => {
        setIsOpen(!isOpen);
    };

    useEffect(() => {
        if (shapeTimeoutRef.current) {
            clearTimeout(shapeTimeoutRef.current);
        }

        if (isOpen) {
            setHeaderShapeClass('rounded-xl');
        } else {
            shapeTimeoutRef.current = setTimeout(() => {
                setHeaderShapeClass('rounded-full');
            }, 300);
        }

        return () => {
            if (shapeTimeoutRef.current) {
                clearTimeout(shapeTimeoutRef.current);
            }
        };
    }, [isOpen]);

    const logoElement = (
        <div className="relative w-5 h-5 flex items-center justify-center">
            <span className="absolute w-1.5 h-1.5 rounded-full bg-gray-600 dark:bg-gray-200 top-0 left-1/2 transform -translate-x-1/2 opacity-80"></span>
            <span className="absolute w-1.5 h-1.5 rounded-full bg-gray-600 dark:bg-gray-200 left-0 top-1/2 transform -translate-y-1/2 opacity-80"></span>
            <span className="absolute w-1.5 h-1.5 rounded-full bg-gray-600 dark:bg-gray-200 right-0 top-1/2 transform -translate-y-1/2 opacity-80"></span>
            <span className="absolute w-1.5 h-1.5 rounded-full bg-gray-600 dark:bg-gray-200 bottom-0 left-1/2 transform -translate-x-1/2 opacity-80"></span>
        </div>
    );

    const navLinksData = [
        { label: 'Templates', href: '/templates' },
        { label: 'Library', href: '/assets' },
        { label: 'Ad Studio', href: 'https://ad-studio-dev.deriv.ai/' },
    ];

    return (
        <header className={`fixed top-6 left-1/2 transform -translate-x-1/2 z-20
                       flex flex-col items-center
                       pl-6 pr-6 py-3 backdrop-blur-md
                       ${headerShapeClass}
                       border border-gray-200 dark:border-gray-700 
                       bg-white/90 dark:bg-[#1f1f1f]/90
                       shadow-lg shadow-black/5 dark:shadow-black/20
                       w-[calc(100%-2rem)] sm:w-auto
                       transition-[border-radius] duration-0 ease-in-out`}>

            <div className="flex items-center justify-between w-full gap-x-6 sm:gap-x-8">
                <div className="flex items-center cursor-pointer" onClick={() => navigate({ to: '/' })}>
                    {logoElement}
                </div>

                <nav className="hidden sm:flex items-center space-x-4 sm:space-x-6 text-sm">
                    {navLinksData.map((link) => {
                        // Handle external links differently
                        if (link.href.startsWith('http')) {
                            return (
                                <a
                                    key={link.href}
                                    href={link.href}
                                    target="_blank"
                                    rel="noopener noreferrer"
                                    className="group relative inline-block overflow-hidden h-5 flex items-center text-sm"
                                >
                                    <div className="flex flex-col transition-transform duration-400 ease-out transform group-hover:-translate-y-1/2">
                                        <span className="text-gray-700 dark:text-gray-300">{link.label}</span>
                                        <span className="text-gray-900 dark:text-white">{link.label}</span>
                                    </div>
                                </a>
                            );
                        }
                        return (
                            <AnimatedNavLink key={link.href} to={link.href}>
                                {link.label}
                            </AnimatedNavLink>
                        );
                    })}
                </nav>

                {/* Middle section - for canvas header compatibility */}
                {middle && (
                    <div className="hidden sm:flex items-center">
                        {middle}
                    </div>
                )}

                {/* Right section - show auth buttons, settings, user menu, or custom right content */}
                {right ? (
                    <div className="hidden sm:flex items-center gap-2 sm:gap-3">
                        {right}
                    </div>
                ) : (
                    <div className="hidden sm:flex items-center gap-2 sm:gap-3">
                        {/* Settings button - shown when logged in */}
                        {user && (
                            <button
                                onClick={() => setShowSettingsDialog(true)}
                                className="p-2 text-gray-700 dark:text-gray-300 hover:text-gray-900 dark:hover:text-white hover:bg-gray-100 dark:hover:bg-white/10 rounded-full transition-colors duration-200"
                                aria-label="Settings"
                            >
                                <Settings className="w-4 h-4" />
                            </button>
                        )}

                        {/* UserMenu - handles both logged in (avatar/name) and logged out (Sign In/Sign Up) states */}
                        <UserMenu />
                    </div>
                )}

                <button
                    className="sm:hidden flex items-center justify-center w-8 h-8 text-gray-700 dark:text-gray-300 hover:text-gray-900 dark:hover:text-white focus:outline-none transition-colors"
                    onClick={toggleMenu}
                    aria-label={isOpen ? 'Close Menu' : 'Open Menu'}
                >
                    {isOpen ? (
                        <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M6 18L18 6M6 6l12 12"></path>
                        </svg>
                    ) : (
                        <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M4 6h16M4 12h16M4 18h16"></path>
                        </svg>
                    )}
                </button>
            </div>

            <div className={`sm:hidden flex flex-col items-center w-full transition-all ease-in-out duration-300 overflow-hidden
                       ${isOpen ? 'max-h-[1000px] opacity-100 pt-4' : 'max-h-0 opacity-0 pt-0 pointer-events-none'}`}>
                <nav className="flex flex-col items-center space-y-4 text-base w-full">
                    {navLinksData.map((link) => {
                        if (link.href.startsWith('http')) {
                            return (
                                <a
                                    key={link.href}
                                    href={link.href}
                                    target="_blank"
                                    rel="noopener noreferrer"
                                    className="text-gray-700 dark:text-gray-300 hover:text-gray-900 dark:hover:text-white transition-colors w-full text-center"
                                >
                                    {link.label}
                                </a>
                            );
                        }
                        return (
                            <Link
                                key={link.href}
                                to={link.href}
                                className="text-gray-700 dark:text-gray-300 hover:text-gray-900 dark:hover:text-white transition-colors w-full text-center"
                                onClick={() => setIsOpen(false)}
                            >
                                {link.label}
                            </Link>
                        );
                    })}
                </nav>

                {/* Mobile: Settings and UserMenu */}
                <div className="flex flex-col items-center space-y-4 mt-4 w-full">
                    {user && (
                        <button
                            onClick={() => {
                                setShowSettingsDialog(true);
                                setIsOpen(false);
                            }}
                            className="w-full px-4 py-2 text-gray-700 dark:text-gray-300 hover:text-gray-900 dark:hover:text-white hover:bg-gray-100 dark:hover:bg-white/10 rounded-full transition-colors duration-200 flex items-center justify-center gap-2"
                        >
                            <Settings className="w-4 h-4" />
                            <span>Settings</span>
                        </button>
                    )}
                    <div className="w-full flex justify-center">
                        <UserMenu />
                    </div>
                </div>
            </div>
        </header>
    );
}

